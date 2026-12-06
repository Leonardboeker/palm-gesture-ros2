"""
Serve a Windows webcam as an MJPEG stream, so a ROS 2 node in WSL2 can read it.

Runs on WINDOWS (not in WSL), needs only opencv-python:
    python webcam_mjpeg_server.py [camera_index] [port]
Then in WSL:
    ros2 launch palm_detector palm_demo.launch.py source:=http://127.0.0.1:8090/stream.mjpg

Binds to 127.0.0.1 only: with WSL2 mirrored networking WSL reaches it, the LAN does not.
shortcut: one camera reader shared by all clients, no auth; fine for localhost only.
"""
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

CAM = int(sys.argv[1]) if len(sys.argv) > 1 else 0
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8090

latest = None  # last JPEG bytes
lock = threading.Lock()


def grab():
    global latest
    cap = cv2.VideoCapture(CAM, cv2.CAP_DSHOW)
    if not cap.isOpened():
        sys.exit(f'cannot open camera {CAM}')
    while True:
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.05)
            continue
        ok, jpg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ok:
            with lock:
                latest = jpg.tobytes()


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path != '/stream.mjpg':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type',
                         'multipart/x-mixed-replace; boundary=frame')
        self.end_headers()
        try:
            while True:
                with lock:
                    jpg = latest
                if jpg is not None:
                    self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\n'
                                     + f'Content-Length: {len(jpg)}\r\n\r\n'.encode()
                                     + jpg + b'\r\n')
                time.sleep(1 / 30)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    threading.Thread(target=grab, daemon=True).start()
    print(f'camera {CAM} -> http://127.0.0.1:{PORT}/stream.mjpg  (Ctrl+C to stop)')
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
