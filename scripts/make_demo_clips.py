"""
Cut the screen recordings into README clips, with the face pixelated.

Runs in WSL (needs opencv + mediapipe 0.10.21). Writes intermediate mp4s;
ffmpeg turns them into GIFs (see README, "Demo media").

    python3 make_demo_clips.py hand  <hand_recording.mp4>  out_hand.mp4
    python3 make_demo_clips.py robot <robot_recording.mp4> out_robot.mp4 [start_s] [end_s]
    python3 make_demo_clips.py teleop <teleop_recording.mp4> out_teleop.mp4 [start_s] [end_s]

Crop boxes are for my screen recordings (x0, y0, x1, y1 in pixels).
shortcut: fixed crop boxes for these two recordings; pass new ones for other layouts.
"""
import sys

import cv2
import mediapipe as mp
import numpy as np

HAND_CAM = (18, 138, 1126, 1095)        # camera image in the 1126x1186 recording
ROBOT_RVIZ = (300, 260, 1580, 1460)     # robot area of RViz in the 3818x2290 recording
ROBOT_CAM = (2432, 212, 3712, 1172)     # camera image in the same recording
TELEOP_RVIZ = (500, 440, 1500, 1440)    # robot area in the 3802x2240 teleop recording
TELEOP_CAM = (2216, 116, 3496, 1070)    # camera image in the same recording
CAPTIONS = {
    'robot': ['webcam -> /palm_state', 'open palm, then fist', '= GRIP',
              'palm_ur10 -> MoveIt 2', 'plans around the pillar',
              'UR10e waves back'],
    'teleop': ['webcam -> /palm_fingers', '1 finger  = reset',
               '2 / 3 / 4 = X / Y / Z', 'fist      = hold',
               'hand up/down from anchor', '-> MoveIt Servo'],
}

detector = mp.solutions.face_detection.FaceDetection(
    model_selection=0, min_detection_confidence=0.4)
last_box = None


def pixelate_face(img):
    """Pixelate the largest face; keep the last box if the hand hides it."""
    global last_box
    h, w = img.shape[:2]
    res = detector.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    if res.detections:
        b = max(res.detections,
                key=lambda d: d.location_data.relative_bounding_box.width)
        r = b.location_data.relative_bounding_box
        # Grow the box: hair above, chin below, ears at the sides.
        x0, y0 = r.xmin - 0.25 * r.width, r.ymin - 0.6 * r.height
        x1, y1 = r.xmin + 1.25 * r.width, r.ymin + 1.25 * r.height
        last_box = (max(0, int(x0 * w)), max(0, int(y0 * h)),
                    min(w, int(x1 * w)), min(h, int(y1 * h)))
    if last_box is None:
        return img
    x0, y0, x1, y1 = last_box
    roi = img[y0:y1, x0:x1]
    if roi.size:
        small = cv2.resize(roi, (10, 10), interpolation=cv2.INTER_LINEAR)
        img[y0:y1, x0:x1] = cv2.resize(small, (x1 - x0, y1 - y0),
                                       interpolation=cv2.INTER_NEAREST)
    return img


def crop(img, box):
    x0, y0, x1, y1 = box
    return img[y0:y1, x0:x1]


def main():
    mode, src, dst = sys.argv[1:4]
    t0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    t1 = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    out = None
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = i / fps
        i += 1
        if t < t0 or t > t1:
            continue
        if mode == 'hand':
            img = pixelate_face(crop(frame, HAND_CAM).copy())
        else:
            box_rviz, box_cam = ((ROBOT_RVIZ, ROBOT_CAM) if mode == 'robot'
                                 else (TELEOP_RVIZ, TELEOP_CAM))
            rviz = cv2.resize(crop(frame, box_rviz), (768, 720))
            cam = pixelate_face(crop(frame, box_cam).copy())
            cam = cv2.resize(cam, (336, 252))
            # Side panel in the RViz background colour: camera + captions.
            panel = np.full((720, 368, 3), rviz[5, 5], np.uint8)
            panel[60:312, 16:352] = cam
            font = cv2.FONT_HERSHEY_SIMPLEX
            lines = CAPTIONS[mode]
            for y, text in zip([40, 350, 380, 410, 470, 500], lines):
                cv2.putText(panel, text, (16, y), font, 0.7,
                            (235, 235, 235), 1, cv2.LINE_AA)
            img = cv2.hconcat([rviz, panel])
        if out is None:
            h, w = img.shape[:2]
            out = cv2.VideoWriter(dst, cv2.VideoWriter_fourcc(*'mp4v'),
                                  fps, (w, h))
        out.write(img)
    out.release()
    print(f'{dst}: {i} frames read')


if __name__ == '__main__':
    main()
