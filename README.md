# palm-gesture-ros2

Two small ROS 2 Python packages: a webcam node that detects whether my palm is **open or closed** and publishes it as a
number, and a second node that listens to that number and acts on it.

Course task for *Advanced Technology* (MRAC, IAAC Barcelona, December 2026).

```
 webcam ──► palm_detector ──► /palm_state (std_msgs/Int32) ──► palm_listener
            MediaPipe Hands      0 no hand                      prints changes,
            + finger rule        1 open                         counts "grips"
                                 2 closed                       (open → closed)
                                 3 unsure
```

| File | What it is |
|---|---|
| `palm_detector/` | package 1: camera → MediaPipe → open/closed → `/palm_state` |
| `palm_listener/` | package 2: subscribes to `/palm_state`, prints, counts grips |
| `palm_detector/launch/palm_demo.launch.py` | starts both nodes |
| `scripts/fake_palm_pub.py` | publishes a fixed sequence, to test the listener without a camera |
| [`SENSING.md`](SENSING.md) | task point 5: what I want to sense for my thesis, and where I need a point cloud |
| [`PROMPTS.md`](PROMPTS.md) | task point 4: how this repo was made with an AI assistant, real prompts |

## Humble or Jazzy?

The class uses **ROS 2 Humble** (Ubuntu 22.04). My laptop runs WSL2 with **Ubuntu 24.04 and ROS 2 Jazzy**. For this task
nothing differs: `rclpy`, `std_msgs`, `ament_python`, colcon and launch files work the same. It should build on Humble
unchanged (not tested there).

## How the open/closed rule works

MediaPipe Hands gives 21 landmarks per hand. For the index, middle, ring and little finger, a finger counts as
**extended** when its tip is more than 1.1 × farther from the wrist than its middle joint (PIP). Distances instead of
"tip above joint" so the hand may be turned. The thumb is left out (least reliable in 2D).

- 3 or 4 fingers extended → **1 open**
- 0 extended → **2 closed**
- 1 or 2 → **3 unsure** (the listener ignores it for grips)
- no hand → **0**

The rule is a pure function, `classify()`, with unit tests on synthetic hands (`palm_detector/test/test_classify.py`).

## Install (WSL2 Ubuntu 24.04 + ROS 2 Jazzy)

```bash
sudo apt install ros-jazzy-desktop python3-opencv python3-colcon-common-extensions   # if not there yet
python3 -m pip install --user --break-system-packages "mediapipe==0.10.21" "numpy<2"
```

`mediapipe==0.10.21` is the last version with the `mp.solutions.hands` API (hand model included, no download).
`numpy<2` keeps ROS's `cv_bridge` working.

## Build

```bash
mkdir -p ~/palm_ws/src && cd ~/palm_ws/src
git clone https://github.com/Leonardboeker/palm-gesture-ros2.git
cd ~/palm_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
colcon test && colcon test-result     # 8 tests: 4 rule tests + flake8/pep257
```

## Run

```bash
ros2 daemon start          # see "WSL gotcha" below
ros2 launch palm_detector palm_demo.launch.py source:=0 show_window:=true
```

- `source:=0` camera index; `source:=/path/video.mp4` a video file; `source:=http://host:port/stream` an MJPEG stream.
- `show_window:=true` opens a preview with the label (needs a display; WSLg has one).

Or the two nodes in two terminals, which shows better what a topic is:

```bash
ros2 run palm_detector palm_detector_node --ros-args -p source:=0
ros2 run palm_listener palm_listener_node
ros2 topic echo /palm_state     # third terminal: watch the raw messages
```

Without a camera:

```bash
ros2 run palm_listener palm_listener_node
python3 ~/palm_ws/src/palm-gesture-ros2/scripts/fake_palm_pub.py
```

## Camera in WSL2

WSL2 does not see USB webcams by default. Two ways:

1. **usbipd-win** (camera goes into Linux): in an admin PowerShell `usbipd bind --busid <id>`, then
   `usbipd attach --wsl --busid <id>`; the camera then shows up as `/dev/video0`. While attached, Windows cannot use it.
2. **Stream from Windows** (camera stays in Windows, what I use): on Windows, with `opencv-python` installed,
   `python scripts\webcam_mjpeg_server.py 0 8090`, then in WSL
   `ros2 launch palm_detector palm_demo.launch.py source:=http://127.0.0.1:8090/stream.mjpg`.
   The server binds to 127.0.0.1 only; WSL reaches it through mirrored networking (`networkingMode=mirrored` in
   `.wslconfig`). With the default NAT networking use the Windows host IP instead and bind to it.

## WSL gotcha: nodes that don't find each other

On my machine (WSL2, mirrored networking, Fast DDS), two nodes started with `ros2 run` did **not** see each other unless the
ROS 2 daemon was running. Tested with the stock `demo_nodes_py` talker/listener: 0 messages without the daemon, all messages
with it. Fix: `ros2 daemon start` once per WSL session (any `ros2 topic list` also starts it).
I have not found the root cause yet.

## Test evidence

Recorded on 06.12.2026 (WSL2, Jazzy), without a camera:

```
== fake publisher -> palm_listener
[palm_listener]: received 0: no hand
[palm_listener]: received 1: OPEN
[palm_listener]: received 3: unsure
[palm_listener]: GRIP #1  (open -> closed)
[palm_listener]: received 2: CLOSED
[palm_listener]: received 1: OPEN
[palm_listener]: received 0: no hand
[palm_listener]: received 1: OPEN
[palm_listener]: GRIP #2  (open -> closed)
[palm_listener]: received 2: CLOSED
== launch file, detector on a black test video
[palm_detector]: reading '/tmp/black.avi', publishing /palm_state
[palm_detector]: palm_state = 0 (no hand)
[palm_listener]: received 0: no hand
```

**Live test, 06.12.2026:** laptop webcam streamed from Windows (`scripts/webcam_mjpeg_server.py`) into the detector in WSL;
open palm and fist were recognised and the listener counted the grips (screen recording by me). The thresholds
(1.1 ×, 3 of 4 fingers) worked without tuning; they are not measured on other hands or lighting.

## License

MIT
