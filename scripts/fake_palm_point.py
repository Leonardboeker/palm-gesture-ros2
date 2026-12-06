"""
Fake hand for palm_teleop: publishes /palm_point + /palm_fingers in phases and
prints the tool position (tf base_link -> tool0) at the end of each phase.

    python3 fake_palm_point.py
"""
import time

from geometry_msgs.msg import PointStamped
import rclpy
from std_msgs.msg import Int32
from tf2_ros import Buffer, TransformListener

SIZE = 0.2
PHASES = [  # (name, seconds, fingers, (x, y, size) or None)
    ('2 fingers, hand still', 2.0, 2, (0.3, 0.7, SIZE)),
    ('2 fingers, hand up', 2.0, 2, (0.3, 0.45, SIZE)),
    ('3 fingers, still', 1.5, 3, (0.3, 0.45, SIZE)),
    ('3 fingers, hand down', 2.0, 3, (0.3, 0.7, SIZE)),
    ('4 fingers, still', 1.5, 4, (0.3, 0.7, SIZE)),
    ('4 fingers, hand up', 2.0, 4, (0.3, 0.45, SIZE)),
    ('fist, hand far up', 2.0, 0, (0.3, 0.1, SIZE)),
    ('no hand', 1.0, -1, None),
    ('1 finger: reset', 8.0, 1, (0.5, 0.5, SIZE)),
]


def main():
    rclpy.init()
    node = rclpy.create_node('fake_palm_point')
    pub_s = node.create_publisher(Int32, 'palm_fingers', 10)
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

    spin_for(1.0, -1, None)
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
