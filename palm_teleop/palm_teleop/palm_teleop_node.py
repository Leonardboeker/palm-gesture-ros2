"""
Steer the UR10e tool live with the palm, through MoveIt Servo.

Start: move to the start pose with MoveIt (trajectory controller), switch to
forward_position_controller (the one Servo writes to), set Servo to TWIST,
then stream TwistStamped at 50 Hz from /palm_point + /palm_state.
Open palm = move, fist or no hand = stand still. When the hand comes back
after "no hand", its size is taken as the new "no forward/back" reference.
"""
import threading
import time

from controller_manager_msgs.srv import SwitchController
from geometry_msgs.msg import PointStamped, TwistStamped
from moveit_msgs.srv import ServoCommandType
from palm_teleop.mapping import OPEN, palm_to_velocity
import rclpy
from rclpy.callback_groups import (MutuallyExclusiveCallbackGroup,
                                   ReentrantCallbackGroup)
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import Int32

NO_HAND = 0
# Same as the wave's HOME: tool down, left of the pillar, far from singularities.
START = [1.3, -1.57, 1.57, -1.57, -1.57, 0.0]
STALE_S = 0.3  # a palm point older than this counts as "no hand"


class PalmTeleop(Node):

    def __init__(self):
        super().__init__('palm_teleop')
        p = self.declare_parameter
        p('max_speed', 0.15)
        p('dead_zone', 0.1)
        p('rate', 50.0)
        p('frame', 'base_link')
        p('pillar_size', [0.12, 0.12, 1.0])
        p('pillar_position', [0.55, 0.0, 0.5])
        g = self.get_parameter
        self.max_speed = g('max_speed').value
        self.dead_zone = g('dead_zone').value
        self.frame = g('frame').value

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

        self.point, self.point_time = None, 0.0
        self.state, self.size_ref = NO_HAND, 0.0
        self.create_subscription(PointStamped, 'palm_point', self.on_point,
                                 10, callback_group=self.cb)
        self.create_subscription(Int32, 'palm_state', self.on_state, 10,
                                 callback_group=self.cb)
        self.pub = self.create_publisher(
            TwistStamped, '/servo_node/delta_twist_cmds', 10)
        self.switch_ctrl = self.create_client(
            SwitchController, '/controller_manager/switch_controller',
            callback_group=self.cb)
        self.servo_mode = self.create_client(
            ServoCommandType, '/servo_node/switch_command_type',
            callback_group=self.cb)
        self.rate = g('rate').value
        self.last_v = None

    def add_pillar(self):
        size, pos = self.pillar
        self.moveit2.add_collision_box(
            id='pillar', size=size, position=pos,
            quat_xyzw=[0.0, 0.0, 0.0, 1.0], frame_id='base_link')

    def on_point(self, msg):
        self.point = (msg.point.x, msg.point.y, msg.point.z)
        self.point_time = time.monotonic()

    def on_state(self, msg):
        if msg.data == NO_HAND and self.size_ref:
            self.size_ref = 0.0
            self.get_logger().info('hand gone: will recalibrate')
        self.state = msg.data

    def call(self, client, request, what):
        if not client.wait_for_service(timeout_sec=10.0):
            raise RuntimeError(f'{what}: service not available')
        future = client.call_async(request)
        while not future.done():
            time.sleep(0.05)
        self.get_logger().info(f'{what}: {future.result()}')
        return future.result()

    def prepare(self):
        """Start pose, controller switch, Servo in TWIST mode."""
        self.get_logger().info('moving to the start pose')
        self.moveit2.move_to_configuration(START)
        if not self.moveit2.wait_until_executed():
            raise RuntimeError('start pose failed')
        req = SwitchController.Request()
        req.activate_controllers = ['forward_position_controller']
        req.deactivate_controllers = ['scaled_joint_trajectory_controller']
        req.strictness = SwitchController.Request.STRICT
        if not self.call(self.switch_ctrl, req, 'switch controller').ok:
            raise RuntimeError('controller switch failed')
        req = ServoCommandType.Request(command_type=ServoCommandType.Request.TWIST)
        if not self.call(self.servo_mode, req, 'servo TWIST mode').success:
            raise RuntimeError('servo mode switch failed')
        self.create_timer(1.0 / self.rate, self.tick,
                          callback_group=MutuallyExclusiveCallbackGroup())
        self.get_logger().info('ready: open palm moves the tool, fist stops')

    def tick(self):
        point = self.point
        if time.monotonic() - self.point_time > STALE_S:
            point = None
        if point and self.state == OPEN and not self.size_ref:
            self.size_ref = point[2]
            self.get_logger().info(f'calibrated: palm size {self.size_ref:.3f}')
        v = palm_to_velocity(point, self.state, self.size_ref,
                             self.dead_zone, self.max_speed)
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame
        msg.twist.linear.x, msg.twist.linear.y, msg.twist.linear.z = v
        self.pub.publish(msg)
        moving = any(v)
        if moving != (self.last_v is not None and any(self.last_v)):
            self.get_logger().info(
                'moving' if moving else 'holding still')
        self.last_v = v


def main(args=None):
    rclpy.init(args=args)
    node = PalmTeleop()
    executor = MultiThreadedExecutor(3)
    executor.add_node(node)
    threading.Thread(target=executor.spin, daemon=True).start()
    try:
        node.prepare()
        while rclpy.ok():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
