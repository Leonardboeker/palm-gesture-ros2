"""
Fake hand for palm_teleop: publishes /palm_point + /palm_state in phases and
prints the tool position (tf base_link -> tool0) at the end of each phase.

    python3 fake_palm_point.py
"""
import time

from geometry_msgs.msg import PointStamped
import rclpy
from std_msgs.msg import Int32
from tf2_ros import Buffer, TransformListener

OPEN, CLOSED, NO_HAND = 1, 2, 0
SIZE = 0.2
PHASES = [  # (name, seconds, state, (x, y, size) or None)
    ('calibrate, centre', 1.5, OPEN, (0.5, 0.5, SIZE)),
    ('hand right', 2.0, OPEN, (0.9, 0.5, SIZE)),
    ('hand left', 2.0, OPEN, (0.1, 0.5, SIZE)),
    ('hand up', 2.0, OPEN, (0.5, 0.1, SIZE)),
    ('hand down', 2.0, OPEN, (0.5, 0.9, SIZE)),
    ('hand closer', 2.0, OPEN, (0.5, 0.5, SIZE * 1.8)),
    ('fist far right', 2.0, CLOSED, (0.9, 0.5, SIZE)),
    ('no hand', 1.0, NO_HAND, None),
    ('recalibrate, centre', 1.0, OPEN, (0.5, 0.5, SIZE)),
    ('closer, to pillar x', 5.0, OPEN, (0.5, 0.5, SIZE * 2)),
    ('right, into pillar', 8.0, OPEN, (1.0, 0.5, SIZE)),
]


def main():
    rclpy.init()
    node = rclpy.create_node('fake_palm_point')
    pub_s = node.create_publisher(Int32, 'palm_state', 10)
    pub_p = node.create_publisher(PointStamped, 'palm_point', 10)
    tf = Buffer()
    TransformListener(tf, node)

    def tool():
        while not tf.can_transform('base_link', 'tool0', rclpy.time.Time()):
            rclpy.spin_once(node, timeout_sec=0.1)
        t = tf.lookup_transform('base_link', 'tool0', rclpy.time.Time())
        v = t.transform.translation
        return v.x, v.y, v.z

    def spin_for(seconds, state, point):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            pub_s.publish(Int32(data=state))
            if point:
                m = PointStamped()
                m.point.x, m.point.y, m.point.z = point
                pub_p.publish(m)
            rclpy.spin_once(node, timeout_sec=1 / 30)

    spin_for(1.0, NO_HAND, None)
    before = tool()
    print(f'{"start":22s} tool x={before[0]:+.3f} y={before[1]:+.3f} z={before[2]:+.3f}')
    for name, seconds, state, point in PHASES:
        spin_for(seconds, state, point)
        now = tool()
        d = [a - b for a, b in zip(now, before)]
        print(f'{name:22s} tool x={now[0]:+.3f} y={now[1]:+.3f} z={now[2]:+.3f}'
              f'   moved dx={d[0]:+.3f} dy={d[1]:+.3f} dz={d[2]:+.3f}')
        before = now
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
