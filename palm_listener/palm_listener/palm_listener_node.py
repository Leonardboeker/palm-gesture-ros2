"""
Subscribe to /palm_state and act on it.

Prints every change and counts "grips" (an OPEN followed by a CLOSED),
the event a robot gripper would react to.
"""
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Int32

LABELS = {0: 'no hand', 1: 'OPEN', 2: 'CLOSED', 3: 'unsure'}


class PalmListener(Node):

    def __init__(self):
        super().__init__('palm_listener')
        self.sub = self.create_subscription(
            Int32, 'palm_state', self.on_state, 10)
        self.last = None
        self.last_sure = None  # last OPEN or CLOSED, ignoring no-hand/unsure
        self.grips = 0
        self.get_logger().info('listening on /palm_state')

    def on_state(self, msg):
        state = msg.data
        if state == self.last:
            return
        self.last = state
        label = LABELS.get(state, f'unknown ({state})')
        if state == 2 and self.last_sure == 1:
            self.grips += 1
            self.get_logger().info(f'GRIP #{self.grips}  (open -> closed)')
        if state in (1, 2):
            self.last_sure = state
        self.get_logger().info(f'received {state}: {label}')


def main(args=None):
    rclpy.init(args=args)
    node = PalmListener()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
