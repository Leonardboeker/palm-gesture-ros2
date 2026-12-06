# palm-gesture-ros2

Three small ROS 2 Python packages: a webcam node that detects whether my palm is **open or closed** and publishes it as a
number, a second node that listens to that number, and a third that makes a **UR10e wave back over a wall**, planned
with MoveIt 2 around a collision object, when I close my hand.

Course task for *Advanced Technology* (MRAC, IAAC Barcelona, December 2026).

```
 webcam ──► palm_detector ──► /palm_state (std_msgs/Int32) ──► palm_listener
            MediaPipe Hands      0 no hand                      prints changes,
            + finger rule        1 open                         counts "grips"
                                 2 closed                       (open → closed)
                                 3 unsure          ──► palm_ur10 ──► MoveIt 2 (OMPL) ──► UR10e
                                                       grip → "wave     plans around the   (mock hardware
                                                       over the wall"   "pillar" box       in RViz)
```

| File | What it is |
|---|---|
| `palm_detector/` | package 1: camera → MediaPipe → open/closed → `/palm_state` |
| `palm_listener/` | package 2: subscribes to `/palm_state`, prints, counts grips |
| `palm_detector/launch/palm_demo.launch.py` | starts both nodes |
| `palm_ur10/` | package 3: on a grip, the UR10e swings over a pillar, waves twice, returns (pymoveit2) |
| `palm_ur10/launch/ur10_sim.launch.py` | UR10e with mock hardware + MoveIt 2 + RViz (or the real robot) |
| `palm_ur10/launch/palm_ur10_demo.launch.py` | detector + listener + palm_ur10 |
| `scripts/webcam_mjpeg_server.py` | runs on Windows: webcam as MJPEG stream for WSL2 |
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

## Robot demo: the UR10e waves back (simulation)

When I close my open hand, the UR10e swings from the left of a virtual pillar (12 × 12 cm, 1 m high) to its right side,
waves twice with its forearm and swings back. The pillar is a MoveIt collision object, so OMPL has to plan around it;
a straight sweep would hit it. Grips during a motion are ignored (busy lock). Speed is scaled to 20 %.

Install (Jazzy binaries; afterwards all ROS packages had to be upgraded to the same build, see Gotchas):

```bash
sudo apt install ros-jazzy-ur ros-jazzy-pymoveit2
sudo apt install --only-upgrade 'ros-jazzy-*'
```

Run, three windows:

```bash
# Windows PowerShell: the camera
python scripts\webcam_mjpeg_server.py 0 8090
# WSL 1: robot + MoveIt + RViz
ros2 daemon start && ros2 launch palm_ur10 ur10_sim.launch.py
# WSL 2: hand -> robot
ros2 launch palm_ur10 palm_ur10_demo.launch.py show_window:=true source:=http://127.0.0.1:8090/stream.mjpg
```

How it works:

- `grip.py`: a state counts after 3 equal messages in a row; a grip is a stable OPEN followed by a stable CLOSED
  (6 unit tests).
- `palm_ur10_node.py`: pymoveit2 (`MoveIt2`, UR preset), pipeline `ompl`, 8 joint-space goals
  (home → over the wall → wave × 4 → back over → home). The collision box is re-sent every 2 s because the
  `collision_object` topic is volatile.
- Joint goals and pillar position are parameters (`pillar_size`, `pillar_position`, `velocity_scaling`).

### Real robot (not tested yet)

```bash
ros2 launch palm_ur10 ur10_sim.launch.py use_mock_hardware:=false robot_ip:=<robot ip>
ros2 launch palm_ur10 palm_ur10_demo.launch.py velocity_scaling:=0.1 source:=...
```

Needs the External Control URCap on the pendant pointing at the laptop, and inbound firewall rules for ports
50001–50004. Before any real run: add the table and floor as collision objects, check the wave height (about 1.5 m above
the base) and the ±75° swing against the real cell, keep the pendant speed slider low and a hand on the e-stop.

## Camera in WSL2

WSL2 does not see USB webcams by default. Two ways:

1. **usbipd-win** (camera goes into Linux): in an admin PowerShell `usbipd bind --busid <id>`, then
   `usbipd attach --wsl --busid <id>`; the camera then shows up as `/dev/video0`. While attached, Windows cannot use it.
2. **Stream from Windows** (camera stays in Windows, what I use): on Windows, with `opencv-python` installed,
   `python scripts\webcam_mjpeg_server.py 0 8090`, then in WSL
   `ros2 launch palm_detector palm_demo.launch.py source:=http://127.0.0.1:8090/stream.mjpg`.
   The server binds to 127.0.0.1 only; WSL reaches it through mirrored networking (`networkingMode=mirrored` in
   `.wslconfig`). With the default NAT networking use the Windows host IP instead and bind to it.

## Gotchas

**Mixed ROS builds.** After installing the UR packages, `move_group` and `ros2_control_node` crashed at start with
`symbol lookup error ... eprosima::fastcdr::Cdr::serialize`: the new packages were built against a newer Fast CDR than
the installed one. `sudo apt install --only-upgrade 'ros-jazzy-*'` fixed it.

**`ros2` in PowerShell.** `ros2` only exists inside WSL: type `wsl` first.

### Nodes that don't find each other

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

**Robot test, 06.12.2026 (simulation, mock hardware):** first without camera (fake publisher), log:

```
[palm_ur10]: GRIP -> wave over the wall
[palm_ur10]: step 1/8 ok: home
[palm_ur10]: step 2/8 ok: over the wall
[palm_ur10]: step 3/8 ok: wave   ... step 6/8 ok: wave
[palm_ur10]: step 7/8 ok: back over
[palm_ur10]: step 8/8 ok: home
[palm_ur10]: grip ignored, robot busy
```

Then live with my hand: the robot waved back over the pillar in RViz (screen recording by me).
Not run on the real UR10e.

## License

MIT
