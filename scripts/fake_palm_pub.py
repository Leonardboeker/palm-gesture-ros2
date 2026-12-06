"""
Publish a fixed sequence on /palm_state, to test the listener without a camera.

Source the workspace, then: python3 scripts/fake_palm_pub.py
"""
import rclpy
from std_msgs.msg import Int32

# Repeat each value so a late-joining subscriber still sees every change.
SEQUENCE = [v for v in [0, 1, 3, 2, 1, 0, 1, 2] for _ in range(4)]


def main():
    rclpy.init()
    node = rclpy.create_node('fake_palm')
    pub = node.create_publisher(Int32, 'palm_state', 10)
    values = iter([0] * 6 + SEQUENCE)  # 6 x 0 first: time for discovery

    def tick():
        try:
            pub.publish(Int32(data=next(values)))
        except StopIteration:
            raise SystemExit

    node.create_timer(0.25, tick)
    try:
        rclpy.spin(node)
    except SystemExit:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
