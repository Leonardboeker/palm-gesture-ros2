"""
On a grip (open palm, then fist) the UR10e waves back over a wall.

/palm_state -> GripDetector -> MoveIt 2 (OMPL, via pymoveit2) plans around a
collision box "pillar" -> robot swings to the other side, waves twice, returns.
Grips during a motion are ignored (busy lock), never queued.
"""
import threading

from palm_ur10.grip import GripDetector
import rclpy
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import Int32

# Joint goals in rad: pan, lift, elbow, wrist_1, wrist_2, wrist_3.
HOME = [1.3, -1.57, 1.57, -1.57, -1.57, 0.0]    # left of the pillar
OVER = [-1.3, -1.57, 1.57, -1.57, -1.57, 0.0]   # right of the pillar
WAVE_A = [-1.3, -1.57, 0.2, -1.57, 0.0, 0.0]    # forearm up
WAVE_B = [-1.3, -1.57, 1.0, -1.57, 0.0, 0.0]    # forearm tilted
SEQUENCE = [('home', HOME), ('over the wall', OVER),
            ('wave', WAVE_A), ('wave', WAVE_B),
            ('wave', WAVE_A), ('wave', WAVE_B),
            ('back over', OVER), ('home', HOME)]


class PalmUR10(Node):

    def __init__(self):
        super().__init__('palm_ur10')
        p = self.declare_parameter
        p('velocity_scaling', 0.2)
        p('acceleration_scaling', 0.2)
        p('stable_count', 3)
        p('planning_time', 5.0)
        p('pillar_size', [0.12, 0.12, 1.0])
        p('pillar_position', [0.55, 0.0, 0.5])
        g = self.get_parameter

        # Imported here so grip.py and its tests do not need MoveIt.
        from pymoveit2 import MoveIt2
        from pymoveit2.robots import ur

        cb = ReentrantCallbackGroup()
        self.moveit2 = MoveIt2(
            node=self,
            joint_names=ur.joint_names(),
            base_link_name=ur.base_link_name(),
            end_effector_name=ur.end_effector_name(),
            group_name=ur.MOVE_GROUP_ARM,
            callback_group=cb)
        self.moveit2.max_velocity = g('velocity_scaling').value
        self.moveit2.max_acceleration = g('acceleration_scaling').value
        self.moveit2.pipeline_id = 'ompl'
        self.moveit2.allowed_planning_time = g('planning_time').value
        self.moveit2.num_planning_attempts = 5
        self.base_link = ur.base_link_name()

        self.pillar_size = list(g('pillar_size').value)
        self.pillar_position = list(g('pillar_position').value)
        # The collision_object topic is volatile: re-send so move_group gets it.
        self.create_timer(2.0, self.add_pillar, callback_group=cb)

        self.grip = GripDetector(g('stable_count').value)
        self.busy = threading.Event()
        self.go = threading.Event()
        self.create_subscription(Int32, 'palm_state', self.on_state, 10,
                                 callback_group=cb)
        self.get_logger().info('waiting for a grip (open palm, then fist)')

    def add_pillar(self):
        self.moveit2.add_collision_box(
            id='pillar', size=self.pillar_size,
            position=self.pillar_position, quat_xyzw=[0.0, 0.0, 0.0, 1.0],
            frame_id=self.base_link)

    def on_state(self, msg):
        if not self.grip.update(msg.data):
            return
        if self.busy.is_set():
            self.get_logger().info('grip ignored, robot busy')
            return
        self.get_logger().info('GRIP -> wave over the wall')
        self.busy.set()
        self.go.set()

    def run_sequence(self):
        n = len(SEQUENCE)
        for i, (name, q) in enumerate(SEQUENCE, 1):
            self.moveit2.move_to_configuration(q)
            if not self.moveit2.wait_until_executed():
                self.get_logger().error(f'step {i}/{n} ({name}) failed, abort')
                return
            self.get_logger().info(f'step {i}/{n} ok: {name}')
        self.get_logger().info('done, waiting for the next grip')


def main(args=None):
    rclpy.init(args=args)
    node = PalmUR10()
    executor = MultiThreadedExecutor(2)
    executor.add_node(node)
    threading.Thread(target=executor.spin, daemon=True).start()
    try:
        while rclpy.ok():
            if node.go.wait(timeout=0.5):
                node.go.clear()
                try:
                    node.run_sequence()
                finally:
                    node.busy.clear()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
