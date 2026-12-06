"""
Webcam -> MediaPipe Hands -> /palm_state (std_msgs/Int32) and /palm_point.

/palm_state: 0 = no hand, 1 = palm open, 2 = palm closed (fist), 3 = in between.
/palm_point (geometry_msgs/PointStamped, only while a hand is seen): palm centre
x, y in image coordinates 0..1, z = palm size (bigger = closer to the camera).
/palm_fingers (std_msgs/Int32): extended fingers 0..4 (thumb not counted), -1 = no hand.
"""
import math

import cv2
from geometry_msgs.msg import PointStamped
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Int32

NO_HAND, OPEN, CLOSED, UNSURE = 0, 1, 2, 3
LABELS = {NO_HAND: 'no hand', OPEN: 'OPEN', CLOSED: 'CLOSED', UNSURE: 'unsure'}
# What palm_teleop does with a finger count; shown in the camera window.
TELEOP_MODES = {0: 'hold', 1: 'reset', 2: 'move X', 3: 'move Y', 4: 'move Z'}

# MediaPipe hand landmark ids: (tip, pip) for index, middle, ring, pinky.
WRIST = 0
FINGERS = [(8, 6), (12, 10), (16, 14), (20, 18)]
KNUCKLES = [5, 9, 13, 17]  # MCP joints of index, middle, ring, pinky
MIDDLE_KNUCKLE = 9


def count_extended(points):
    """
    Count extended fingers from 21 (x, y) landmarks.

    A finger is extended when its tip is farther from the wrist than its
    middle joint (PIP). Distances, not y-values, so the hand may be rotated.
    The thumb is left out: it is the least reliable finger in 2D.
    """
    wx, wy = points[WRIST]
    count = 0
    for tip, pip in FINGERS:
        d_tip = math.dist(points[tip], (wx, wy))
        d_pip = math.dist(points[pip], (wx, wy))
        if d_tip > 1.1 * d_pip:
            count += 1
    return count


def classify(points):
    """Return OPEN, CLOSED or UNSURE for one hand, NO_HAND for None."""
    if points is None:
        return NO_HAND
    n = count_extended(points)
    if n >= 3:
        return OPEN
    if n == 0:
        return CLOSED
    return UNSURE


def palm_point(points):
    """
    Return (x, y, size) of the palm from 21 (x, y) landmarks.

    Centre = mean of wrist and the four knuckles, which stay put when the
    fingers curl, so the point does not jump between open palm and fist.
    Size = wrist to middle knuckle: grows as the hand comes closer.
    """
    ids = [WRIST] + KNUCKLES
    x = sum(points[i][0] for i in ids) / len(ids)
    y = sum(points[i][1] for i in ids) / len(ids)
    return x, y, math.dist(points[WRIST], points[MIDDLE_KNUCKLE])


def open_source(source):
    """'0' -> camera index 0; anything else -> file path or stream URL."""
    return cv2.VideoCapture(int(source) if source.isdigit() else source)


class PalmDetector(Node):

    def __init__(self):
        super().__init__('palm_detector')
        self.declare_parameter('source', '0')
        self.declare_parameter('show_window', False)
        source = self.get_parameter('source').value
        self.show = self.get_parameter('show_window').value

        self.cap = open_source(source)
        if not self.cap.isOpened():
            raise RuntimeError(f'cannot open video source {source!r}')

        # Imported here so the pure functions above can be tested without it.
        import mediapipe as mp
        self.hands = mp.solutions.hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5)

        self.pub = self.create_publisher(Int32, 'palm_state', 10)
        self.pub_point = self.create_publisher(PointStamped, 'palm_point', 10)
        self.pub_fingers = self.create_publisher(Int32, 'palm_fingers', 10)
        self.overlay_fingers, self.anchor_y = None, None
        self.last = None
        self.timer = self.create_timer(1 / 30, self.tick)
        self.get_logger().info(
            f'reading {source!r}, publishing /palm_state, /palm_point, /palm_fingers')

    def tick(self):
        ok, frame = self.cap.read()
        if not ok:
            self.get_logger().warn('no frame (end of video or camera lost)',
                                   throttle_duration_sec=2.0)
            return
        result = self.hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        points = None
        if result.multi_hand_landmarks:
            lm = result.multi_hand_landmarks[0].landmark
            points = [(p.x, p.y) for p in lm]
        state = classify(points)

        self.pub.publish(Int32(data=state))
        fingers = -1 if points is None else count_extended(points)
        self.pub_fingers.publish(Int32(data=fingers))
        if points is not None:
            msg = PointStamped()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = 'camera'
            msg.point.x, msg.point.y, msg.point.z = palm_point(points)
            self.pub_point.publish(msg)
        if state != self.last:
            self.get_logger().info(f'palm_state = {state} ({LABELS[state]})')
            self.last = state

        if self.show:
            self.draw(frame, state, fingers, points)
            cv2.imshow('palm_detector', frame)
            cv2.waitKey(1)

    def draw(self, frame, state, fingers, points):
        """Label, finger count, teleop mode and (roughly) the teleop anchor."""
        h, w = frame.shape[:2]
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(frame, LABELS[state], (20, 40), font, 1.2, (0, 255, 0), 2)
        if fingers < 0:
            self.overlay_fingers = None
            return
        x, y, _ = palm_point(points)
        if fingers != self.overlay_fingers:  # palm_teleop also anchors here
            self.overlay_fingers, self.anchor_y = fingers, y
        mode = TELEOP_MODES.get(fingers, '')
        cv2.putText(frame, f'{fingers} fingers: {mode}', (20, 80), font, 0.9,
                    (0, 255, 255), 2)
        ay = int(self.anchor_y * h)
        cv2.line(frame, (0, ay), (w, ay), (0, 255, 255), 1)
        cv2.circle(frame, (int(x * w), int(y * h)), 8, (0, 255, 255), -1)

    def destroy_node(self):
        self.cap.release()
        self.hands.close()
        cv2.destroyAllWindows()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = PalmDetector()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
