"""
Webcam -> MediaPipe Hands -> /palm_state (std_msgs/Int32).

Values: 0 = no hand, 1 = palm open, 2 = palm closed (fist), 3 = in between.
"""
import math

import cv2
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Int32

NO_HAND, OPEN, CLOSED, UNSURE = 0, 1, 2, 3
LABELS = {NO_HAND: 'no hand', OPEN: 'OPEN', CLOSED: 'CLOSED', UNSURE: 'unsure'}

# MediaPipe hand landmark ids: (tip, pip) for index, middle, ring, pinky.
WRIST = 0
FINGERS = [(8, 6), (12, 10), (16, 14), (20, 18)]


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
        self.last = None
        self.timer = self.create_timer(1 / 30, self.tick)
        self.get_logger().info(f'reading {source!r}, publishing /palm_state')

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
        if state != self.last:
            self.get_logger().info(f'palm_state = {state} ({LABELS[state]})')
            self.last = state

        if self.show:
            cv2.putText(frame, LABELS[state], (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 2)
            cv2.imshow('palm_detector', frame)
            cv2.waitKey(1)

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
