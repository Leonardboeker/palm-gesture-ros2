"""
Steer the UR10e tool with finger gestures, through MoveIt Servo.

/palm_fingers picks the mode (see mapping.py): fist or no hand = hold,
1 finger = reset to the start pose, 2 / 3 / 4 fingers = move along base
X / Y / Z. The hand height when a mode starts is the anchor; moving the hand
up or down from it sets the speed. A new gesture means a new anchor, so the
robot never runs off on its own.

Start and reset: move to the start pose with MoveIt on the trajectory
controller, then switch to forward_position_controller (Servo writes to it).
"""
import threading
import time

from controller_manager_msgs.srv import SwitchController
from geometry_msgs.msg import PointStamped, TwistStamped
from moveit_msgs.srv import ServoCommandType
from palm_teleop.mapping import (AXES, axis_velocity, HOLD,
                                 mode_from_fingers, ModeFilter, RESET)
import rclpy
from rclpy.callback_groups import (MutuallyExclusiveCallbackGroup,
                                   ReentrantCallbackGroup)
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import Int32

# Same as the wave's HOME: tool down, left of the pillar, far from singularities.
START = [1.3, -1.57, 1.57, -1.57, -1.57, 0.0]
STALE_S = 0.3  # a palm point older than this counts as "no hand"
TRAJ, FWD = 'scaled_joint_trajectory_controller', 'forward_position_controller'


class PalmTeleop(Node):

    def __init__(self):
        super().__init__('palm_teleop')
        p = self.declare_parameter
        p('max_speed', 0.1)
        p('dead_zone', 0.04)
        p('full_travel', 0.25)
        p('stable_count', 4)
        p('rate', 50.0)
        p('pillar_size', [0.12, 0.12, 1.0])
        p('pillar_position', [0.55, 0.0, 0.5])
        g = self.get_parameter
        self.max_speed = g('max_speed').value
        self.dead_zone = g('dead_zone').value
        self.full = g('full_travel').value
        self.rate = g('rate').value

        from pymoveit2 import MoveIt2
        from pymoveit2.robots import ur

        self.cb = ReentrantCallbackGroup()
        self.moveit2 = MoveIt2(
            node=self, joint_names=ur.joint_names(),
            base_link_name=ur.base_link_name(),
            end_effector_name=ur.end_effector_name(),
            group_name=ur.MOVE_GROUP_ARM, callback_group=self.cb)
        self.moveit2.max_velocity = 0.2
        self.moveit2.max_acceleration = 0.2
        self.pillar = (list(g('pillar_size').value),
                       list(g('pillar_position').value))
        self.create_timer(2.0, self.add_pillar, callback_group=self.cb)

        self.lock = threading.Lock()
        self.filter = ModeFilter(g('stable_count').value)
        self.mode, self.anchor_y = HOLD, None
        self.point, self.point_time = None, 0.0
        self.busy = threading.Event()     # set while resetting
        self.reset_now = threading.Event()
        self.create_subscription(PointStamped, 'palm_point', self.on_point,
                                 10, callback_group=self.cb)
        self.create_subscription(Int32, 'palm_fingers', self.on_fingers, 10,
                                 callback_group=self.cb)
        self.pub = self.create_publisher(
            TwistStamped, '/servo_node/delta_twist_cmds', 10)
        self.switch_ctrl = self.create_client(
            SwitchController, '/controller_manager/switch_controller',
            callback_group=self.cb)
        self.servo_mode = self.create_client(
            ServoCommandType, '/servo_node/switch_command_type',
            callback_group=self.cb)

    def add_pillar(self):
        size, pos = self.pillar
        self.moveit2.add_collision_box(
            id='pillar', size=size, position=pos,
            quat_xyzw=[0.0, 0.0, 0.0, 1.0], frame_id='base_link')

    def on_point(self, msg):
        with self.lock:
            self.point = (msg.point.x, msg.point.y, msg.point.z)
            self.point_time = time.monotonic()

    def on_fingers(self, msg):
        mode = self.filter.update(mode_from_fingers(msg.data))
        with self.lock:
            if mode == self.mode:
                return
            self.mode = mode
            y = self.point[1] if self.point else None
            self.anchor_y = y if mode in AXES else None
        self.get_logger().info(
            f'mode: {mode}' + (f', anchor at {y:.2f}' if mode in AXES else ''))
        if mode == RESET and not self.busy.is_set():
            self.busy.set()
            self.reset_now.set()

    def call(self, client, request, what):
        if not client.wait_for_service(timeout_sec=10.0):
            raise RuntimeError(f'{what}: service not available')
        future = client.call_async(request)
        while not future.done():
            time.sleep(0.05)
        return future.result()

    def switch(self, activate, deactivate):
        req = SwitchController.Request()
        req.activate_controllers = [activate]
        req.deactivate_controllers = [deactivate]
        req.strictness = SwitchController.Request.STRICT
        if not self.call(self.switch_ctrl, req, 'switch controller').ok:
            raise RuntimeError(f'switch to {activate} failed')

    def go_to_start(self, first=False):
        """Trajectory controller -> MoveIt to START -> back to Servo's controller."""
        if not first:
            self.switch(TRAJ, FWD)
        self.moveit2.move_to_configuration(START)
        ok = self.moveit2.wait_until_executed()
        self.switch(FWD, TRAJ)
        self.get_logger().info('at start pose' if ok else 'start pose failed')

    def prepare(self):
        self.get_logger().info('moving to the start pose')
        self.go_to_start(first=True)
        req = ServoCommandType.Request(command_type=ServoCommandType.Request.TWIST)
        if not self.call(self.servo_mode, req, 'servo TWIST mode').success:
            raise RuntimeError('servo mode switch failed')
        self.create_timer(1.0 / self.rate, self.tick,
                          callback_group=MutuallyExclusiveCallbackGroup())
        self.get_logger().info(
            'ready: fist = hold, 1 finger = reset, 2/3/4 = move X/Y/Z '
            '(hand up/down from where the gesture started)')

    def tick(self):
        with self.lock:
            fresh = time.monotonic() - self.point_time <= STALE_S
            y = self.point[1] if (self.point and fresh) else None
            mode, anchor = self.mode, self.anchor_y
        if self.busy.is_set():
            mode = HOLD
        v = axis_velocity(mode, anchor, y, self.dead_zone, self.full,
                          self.max_speed)
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_link'
        msg.twist.linear.x, msg.twist.linear.y, msg.twist.linear.z = v
        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = PalmTeleop()
    executor = MultiThreadedExecutor(3)
    executor.add_node(node)
    threading.Thread(target=executor.spin, daemon=True).start()
    try:
        node.prepare()
        while rclpy.ok():
            if node.reset_now.wait(timeout=0.5):
                node.reset_now.clear()
                node.get_logger().info('reset: back to the start pose')
                try:
                    node.go_to_start()
                finally:
                    node.busy.clear()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
