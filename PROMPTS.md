# How we prompted

> One spoken sentence in, a tested ROS 2 repo and a waving UR10e out, in one evening.
> The trick is not a magic prompt. It is how the work is set up around the prompts.

Task point 4: *show how we are prompting.* Below: first the method, then a playbook distilled from this run, and at the end the raw log with what I actually said.

Setup: Claude Code (Anthropic, Claude Opus 5.5) in the Claude desktop app, Windows 11 + WSL2 Ubuntu 24.04, ROS 2 Jazzy.

## The method in seven moves

| # | Move | What I did here | Why it works |
|---|---|---|---|
| 1 | **Orchestrator + topic sessions** | One AI session coordinates my thesis; this task got its own session, started from a written brief. | The task session starts clean and focused; the thesis context stays out of its way. |
| 2 | **Brief, not chat** | The brief lists checked facts (Jazzy not Humble, webcam not visible in WSL, mediapipe missing), the deliverables and the topic contract (`Int32` on `/palm_state`, 0/1/2). | The AI builds against facts instead of guessing, and both packages agree on the interface before any code exists. |
| 3 | **Guardrails up front** | No installs without my OK, push only after my OK, no secrets or partner data, no windows on my desktop. | I can let the AI run long stretches alone, because the risky steps always come back to me. |
| 4 | **Make it ask once, with options** | The first move was one multiple-choice question (installs, deadline), after the AI had checked the machine itself. | Two clicks from me replaced a long back-and-forth. |
| 5 | **Testable without hardware** | Open/closed rule as a pure function with unit tests; fake publisher; black test video; headless robot run (8/8 steps). | Everything was proven before I held my hand up or the robot was in the room. |
| 6 | **Plan with the stronger model, build with the fast one** | For the robot extension: "Make a plan with Fable and then let's execute it." The plan named the risks, and one of them (Fast CDR crash) really happened. | Hard design calls get the big model; the known risk was fixed in one command instead of an hour of debugging. |
| 7 | **The human stays the judge** | I chose the camera route, approved installs, typed `sudo`, ran the live demo, reviewed the file list, gave the push OK. | The AI does the volume; decisions and anything irreversible stay with me. |

## The playbook: six prompts distilled from this run

I speak my instructions in loose German; the coordinating AI session turns them into a structured brief (see log, section 2). After this run I condensed what worked into six reusable English prompts, each with context, a "done means", the interface contract, guardrails and the order of work. They are the template for my next task, not quotes from the log below:

**1. The task**
```text
You are my ROS 2 pair programmer. Context: Windows 11 laptop, WSL2 Ubuntu 24.04, ROS 2 Jazzy
(the course uses Humble; keep the rclpy code compatible). Webcam is on Windows.

Goal: two ament_python packages.
1. palm_detector: webcam -> MediaPipe Hands -> std_msgs/Int32 on /palm_state
   (0 no hand, 1 open, 2 closed, 3 unsure), published every frame.
2. palm_listener: subscribes and prints only changes.
Plus one launch file that starts both.

Done means: colcon build and colcon test pass, the open/closed rule has unit tests that run
without a camera, and I can see the value change live when I open and close my hand.

Rules: no installs or downloads without my OK, list them first. Never push to GitHub without my OK.
Before writing code: check my machine yourself, then ask me everything you need in ONE message
with options to pick from.
```

**2. The camera decision**
```text
Take the Windows MJPEG stream route, not usbipd. I want the camera to stay usable in Windows.
Explain in 3 lines how the frame gets from Windows into the WSL node, then build it.
```

**3. Make the logic testable**
```text
Write the open/closed rule as a pure function, separate from ROS. Explain the geometric rule
in two sentences so I can defend it. Test it with synthetic landmarks: open hand, fist, 2 fingers,
no hand.
```

**4. The extension: plan with the stronger model first**
```text
Extension: when /palm_state goes OPEN then CLOSED (a grip), a UR10e should do a funny action
and plan around an obstacle with MoveIt 2. Robot is not available tonight, so simulation first.

Hand the planning to a stronger model (Fable). The plan must contain: which packages
(apt binaries vs source), which Python MoveIt API, 3 action ideas with one pick, joint goals,
obstacle pose, and a ranked list of risks with the fix for each. Show me the plan before you build.
```

**5. Build and verify**
```text
Build the plan. Verify headless first: fake publisher sends grips, log every motion step,
report steps passed / failed. Only then tell me the two commands to run it live with RViz.
```

**6. Hand-in**
```text
Prepare the repo for review by my instructor: README with quick start, a diagram of the data flow,
test evidence, known limits (not tested on the real robot). PROMPTS.md logs my real prompts verbatim
plus what the AI decided and what I decided. Show me the file list before publishing.
```

## The log

### 1. Spoken instruction to the coordinating session (06.12.2026)

I gave the coordinating session a photo of the task sheet and said (spoken, German, transcribed):

> "Ja, wir müssen das jetzt machen. [...] Dann machen wir in der Sub-Session alles so weit wie es geht. Bis wir irgendwas
> haben, was wir zeigen können, [...] dass wir ein GitHub-Repository dazu aufgelegt haben, einen Public One mit einer
> README, dass wir dann Prototyp schicken können oder auch hochladen können, dass wir mal diesen ganzen Prozess einmal
> durcharbeiten."

(English: "Yes, we have to do this now. Then in the sub-session we do everything as far as possible, until we have something
we can show: a public GitHub repository with a README, so that we can send or upload a prototype, and work through the whole
process once.")

### 2. Brief from the coordinating session to this session

The coordinating session wrote a brief file (not in this repo, it lives in my private thesis folder). Its content, shortened:

- The task as written on the sheet (5 points).
- Checked facts: WSL2 Ubuntu 24.04 with ROS 2 **Jazzy** is installed (Humble needs 22.04); the webcam is not visible in WSL
  by default; mediapipe is not installed.
- How to work: teach while building; package 1 `palm_detector` (webcam → MediaPipe Hands → `std_msgs/Int32` on
  `/palm_state`, 0 none / 1 open / 2 closed), package 2 `palm_listener`, one launch file; a `PROMPTS.md` with real prompts;
  a `SENSING.md` from my thesis files, assumptions marked.
- Rules: no installs without my OK; repo is built locally first, I see the file list, push only after my explicit OK; no
  partner data, no secrets; never open windows on my desktop.

And the start prompt of this session:

> Start by asking Leo in one message: the deadline and where to submit, and OK for the needed installs (list them: e.g.
> mediapipe in WSL, usbipd-win for the webcam). Then build package 1 (palm open/closed → topic) and package 2 (listener) in
> WSL ROS 2 Jazzy, teaching Leo each step. Prepare the GitHub repo locally with README, PROMPTS.md and SENSING.md; make it
> public and push only after Leo's explicit OK.

### 3. Questions the AI asked me, and my answers

The AI first checked the machine itself (WSL distro, ROS version, OpenCV, cv_bridge, colcon, usbipd, `/dev/video*`), then
asked one multiple-choice question:

| Question | Options offered | My answer |
|---|---|---|
| Which installs/downloads may I do? | mediapipe in WSL (pip) · download the MediaPipe hand model file · pass the laptop camera into WSL with usbipd · or a fallback: stream the webcam from Windows as MJPEG | **only mediapipe** |
| Deadline and where to submit? | Mon 07.12. link by mail/Slack · Mon 07.12. IAAC upload · don't know yet | **Mon 07.12., link by mail/Slack** |

### 4. What the AI did with that, and the decisions it made

- Chose `mediapipe==0.10.21` (the last version that still ships the `mp.solutions.hands` API with the hand model inside the
  package), so no separate model download was needed. Pinned `numpy<2` so ROS's `cv_bridge` keeps working.
- Wrote the open/closed rule as a small pure function (`classify`) with four unit tests on synthetic hands, so it can be
  checked without a camera.
- Found a real problem while testing: in this WSL setup, two ROS 2 processes started with `ros2 run` did not find each
  other. It narrowed it down step by step (talker/listener demo, discovery range, transports, CycloneDDS) to one cause:
  discovery only worked while the `ros2 daemon` was running. Workaround documented in the README.
- Tested both packages without a camera: a fake publisher script → listener, and the launch file with the detector on a
  black test video (publishes 0 = no hand).

### 5. What a human did or changed by hand

- Me: the task photo, the spoken go, the two answers above, the review of the file list and the OK to publish.
- Me: chose the camera route "stream from Windows" over usbipd (keeps the camera usable in Windows). The AI wrote
  `scripts/webcam_mjpeg_server.py` and checked that frames arrive in WSL.
- Me: ran the launch file myself with the preview window, tested open palm and fist, recorded the screen. It worked with
  the first thresholds; no code was changed by hand.
- Me: a first try failed because I typed `ros2` in PowerShell instead of inside WSL; the README now says to enter WSL first.

### 6. Going further: the robot reacts (06.12.2026, later)

My prompts (spoken, German, transcribed and translated):

> "Let's work on it a bit more and show that we can also move the UR10 with it; we did that once in a hardware program."

> "Let's think of a funny action the robot does when we make the signal, and best of all it should drive around an
> object with MoveIt."

> "Make a plan with Fable and then let's execute it."

What happened:

- The AI searched my files for the earlier hardware program (a UR10e gesture pick-and-place from February 2026). Only
  its documentation was left, not the source. It also found the IAAC course repo `moveit2-introduction` in my WSL.
- It handed the planning to a second agent on a stronger model (Claude Fable 5.2), with a written brief: facts about my
  machine, the existing packages, what to reuse, and that the robot is not available tonight. The plan chose: Jazzy apt
  binaries (`ros-jazzy-ur`, `ros-jazzy-pymoveit2`) instead of the course repo's Humble driver source; pymoveit2 instead
  of `moveit_py`; the action "wave back over the wall" (options were a high-five and a bow); hand-calculated joint goals
  and a pillar position; a busy lock; and a list of risks.
- I approved the installs and typed the `sudo` commands myself (the AI cannot enter my password).
- First run failed: MoveIt crashed with a Fast CDR symbol error, one of the risks the plan had named. I upgraded all
  ROS packages, after that it worked.
- The AI wrote `palm_ur10` (grip rule with tests, node, two launch files) and ran the full sequence headless with the
  fake publisher (8/8 steps). The hand-calculated poses worked without tuning.
- I ran it live in my own terminals (not inside the AI app), first typing the second launch command into the busy
  terminal by mistake, then in a new window. The robot waved back over the pillar; I recorded the screen.

## Part 3: a harder task, run through the braindump skill (06.12.2026, live log)

This part is logged while it happens. The chain is: my dictated braindump → the `braindump` skill turns it into a
structured prompt → I answer one question → the AI executes. Every step is quoted verbatim.

### 3.1 My braindump (dictated, German, verbatim)

> "Also auch in dem gleichen Repo weitermachen. Ich möchte aber, dass das dann ganz klar definiert ist. Und dann würde
> ich jetzt sagen, dass wir eine dritte Aufgabe zu dem Ganzen machen, wo wir das jetzt nochmal definieren mit dem
> Braindump-Skill. Weißt du, also wir machen jetzt eine dritte, noch komplexere Aufgabe, die überlegen wir uns und dann
> machen wir das mit dem Braindump-Skill und dann kannst du in der Prompt-MD genau diesen Ablauf der Sachen zeigen.
> Dann kannst du es auch ehrlich wiedergeben, ja?"

(English: "Keep going in the same repo, but clearly defined. Let's add a third, more complex task, define it with the
braindump skill, and then PROMPTS.md shows exactly this flow, so it can be told honestly.")

Before this, I had rewritten the `braindump` skill itself: step 0 decides whether a message is a short instruction
(yes, no, quick feedback) that just joins the running context, or a real braindump that gets turned into a prompt with
context, goal, "done means", interface, rules and order of work.

### 3.2 What the skill made of it

I did not type `/braindump`. The skill file had been rewritten minutes before in the same chat, and the AI applied its
rules to my next message by itself. Step 0 classified the message as a braindump (long, dictated, one idea forming
while I speak). The AI then sorted it as the skill says:

- Tasks: define a third, harder task in this repo; build it through the skill; show the flow honestly in PROMPTS.md.
- Decisions already made: same repo; clearly scoped; log live, nothing smoothed afterwards.
- Open: which task exactly.

Before writing the prompt the AI checked my machine on its own: `ros-jazzy-moveit-servo 2.12.4` is already installed,
so the hardest option needs no install. It wrote this prompt (verbatim):

```text
Context: Repo palm-gesture-ros2 (ROS 2 Jazzy, WSL2 Ubuntu 24.04). Existing: palm_detector
(/palm_state, Int32), palm_listener, palm_ur10 (UR10e mock hardware + MoveIt 2, pymoveit2,
waves over a pillar on a grip). moveit_servo 2.12.4 is installed. Real robot not available.

Goal: a third package, palm_teleop. The palm position in the camera image steers the UR10e
tool live in Cartesian space via MoveIt Servo: hand left/right -> tool Y, up/down -> tool Z,
hand size (distance to camera) -> tool X. Fist = hold still. No hand = stop.

Interface: palm_detector additionally publishes geometry_msgs/PointStamped on /palm_point
(x, y normalized 0..1 in the image, z = hand size). /palm_state stays unchanged, so parts 1
and 2 keep working. palm_teleop publishes geometry_msgs/TwistStamped to Servo.

Done means:
- colcon build + colcon test pass for all packages; the mapping point -> twist is a pure
  function with unit tests (dead zone in the centre, speed limit, stop on fist/no hand).
- Headless test: a fake /palm_point script moves the simulated tool left, right, up, down,
  and the logged tool pose follows; fist stops it within 0.2 s.
- Live: I move my hand and the robot in RViz follows; screen recording.
- Servo's collision checking stops the tool before it hits the pillar.

Rules: no installs, pushes or new public files without my OK. Do not break parts 1 and 2.
Log in PROMPTS.md, verbatim and live: this prompt, my answers, what the AI decided, what I did.

Order of work: read the Servo docs and config of the installed version first, write a short
plan with risks (Servo params for ur10e, frame names, rate), show it, then build, test
headless, then give me the live commands.
```

### 3.3 The one question, and my answer

| Question | Options offered | My answer |
|---|---|---|
| Which third task? | Live teleoperation with MoveIt Servo (recommended) · finger count 1–5 as a menu of robot actions · gesture pick-and-place with an attached object | **Live teleoperation** |

### 3.4 The plan the AI wrote before building

The AI read the installed configs first (`ur_moveit_config/config/ur_servo.yaml`, `ur_moveit.launch.py`,
`ur_controllers.yaml`, the mock hardware xacro) and found:

- `ur_moveit.launch.py` already has `launch_servo:=true`; Servo listens on `/servo_node/delta_twist_cmds` and writes
  joint positions to `/forward_position_controller/commands`, not to the trajectory controller the wave uses.
- Servo in this version starts in a command mode that has to be set to TWIST via `/servo_node/switch_command_type`.
- The mock robot starts with the elbow at 0 rad, arm stretched: a singularity, where Servo refuses to move.

Plan:

1. `palm_detector` also publishes `/palm_point`: palm centre (mean of wrist and the four knuckles) in image
   coordinates, z = wrist-to-middle-knuckle distance as a stand-in for distance to the camera. Pure function + test.
2. New package `palm_teleop`: `mapping.py` (pure: point + state → velocity, dead zone, speed limit, stop on fist or no
   hand, tests) and a node that on start moves the robot to the wave's HOME pose with the trajectory controller,
   switches to `forward_position_controller`, sets Servo to TWIST, adds the pillar, then streams twists at 50 Hz.
3. `ur10_sim.launch.py` gets the arguments `launch_servo` and `initial_joint_controller`; a new
   `palm_teleop_demo.launch.py` starts detector + teleop.
4. Headless test with a fake `/palm_point` script, logging the tool pose; then live.

Risks: twist frame (tool vs base axes), controller switch in mock hardware, Servo's high output rate (250 Hz) in
WSL, MJPEG lag making the control feel slow, the pillar stopping Servo too early or not at all.

### 3.5 What happened while building

- The AI built `/palm_point` in the detector, the new package `palm_teleop` (pure mapping function + 6 tests, node,
  launch file) and `scripts/fake_palm_point.py`; `ur10_sim.launch.py` got a `launch_servo` argument.
- First headless run: start pose, controller switch and Servo TWIST mode all worked on the first try; the test script
  crashed because it asked tf for the tool pose before tf had data. Fixed by waiting.
- Second run: all axes moved as planned (about ±12 cm in 2 s each), the fist stopped the tool (2–7 mm run-on).
  A log line ("holding still") appeared several times: two timer callbacks ran in parallel; fixed with a mutually
  exclusive callback group.
- Pillar test, first try: the tool passed beside the pillar (x = 0.43, pillar starts at 0.49), so it proved nothing.
  The test was changed to bring the tool level with the pillar first. Then it stopped at y = 0.27 although it was
  commanded 1.2 m, and the Servo status topic said "Close to a collision, decelerating": the pillar stopped it,
  not a singularity.
- All 25 colcon tests pass. Not yet done: the live run with my hand.

### 3.6 Live test, and my second braindump

I ran the three windows myself. Result in my words: the robot just moved away. This time I asked for the skill
explicitly ("Benutze hier bitte den Skill Brain Dump"), and the AI started it with the Skill tool.

My braindump (dictated, German, verbatim):

> "der Roboter einfach nur wegbewegt. Deswegen müssen wir dieses System mal ein bisschen ausklügeln. Also wir brauchen
> auf jeden Fall auch eine Funktion, die das Ganze resettet, irgendwie die zum Beispiel einen Finger oder sowas, und dann
> vielleicht verschiedene Funktionen für 2 Finger, 3 Finger, 4 Finger. Weißt du, also vielleicht können wir, wenn wir 2
> zeigen, eine Achse steuern, also global eine Achse, wenn wir 3 zeigen, eine andere und 4 auch, weißt du? Genau.
> Benutze hier bitte den Skill Brain Dump."

(English: "The robot just moved away. So we have to think this system through. We definitely need a reset function,
for example one finger, and then different functions for 2, 3, 4 fingers: show 2 to steer one global axis, 3 another,
and 4 as well. Please use the braindump skill here.")

### 3.7 What the skill made of it

Sorted: one task (make teleop deliberate); decisions already made (1 finger = reset, 2/3/4 fingers = one global axis
each, same repo); the AI's guess why the robot ran off, marked as an assumption; three open questions.

The prompt (verbatim):

```text
Context: Repo palm-gesture-ros2, ROS 2 Jazzy in WSL2. palm_teleop steers the UR10e tool through
MoveIt Servo (TwistStamped, base_link, 50 Hz) from /palm_point + /palm_state. Live test by Leo:
the robot just drifted away. Likely cause (assumption, to verify in the log first): velocity is
taken from the offset to the image centre and from the palm size at start, so any hand that is
not exactly centred makes the robot run off.

Goal: make teleop deliberate, one axis at a time, chosen by finger count.
- Fist = hold still. No hand = hold still.
- 1 finger = reset: tool back to the start pose, all anchors cleared.
- 2 fingers = move along base X, 3 = base Y, 4 = base Z. Only that axis moves.
- Motion is relative to an anchor: where the hand is when the gesture starts is zero; moving the
  hand away from the anchor sets the speed (dead zone, limit 0.1 m/s). Changing the gesture sets a
  new anchor, so the robot never runs off on its own.
- A gesture counts only after it is stable for a few frames (like the grip rule).

Interface: palm_detector adds /palm_fingers (std_msgs/Int32, 0..4 extended fingers, -1 no hand).
/palm_state and /palm_point stay unchanged, so parts 1-3 keep working.

Done means:
- Pure functions (finger count, mode from fingers, anchor -> velocity) with unit tests; all colcon
  tests pass.
- Headless: a fake hand script runs reset, X, Y, Z, fist; the log shows that only the chosen
  axis moves, the tool stays put when the hand stays at its anchor, and reset returns to start.
- Live: Leo steers each axis on purpose, screen recording.

Rules: no installs, no push without Leo's OK. Do not break parts 1-3. Log verbatim in PROMPTS.md.

Order of work: check the live log hypothesis against the code, write the mode table, build, test
headless, then give the live commands. The camera overlay shows the active mode and the anchor.
```

The questions, and my answers:

| Question | Options offered | My answer |
|---|---|---|
| With 2, 3 or 4 fingers an axis is chosen. Which hand motion drives it? | up/down for all (recommended) · natural per axis · left/right for all | **up/down for all** |
| What does 1 finger (reset) do? | drive back to the start pose (recommended) · only stop and set new anchors | **drive back to the start pose** |
| The open hand counts as 4 fingers (thumb ignored). Add the thumb? | no, 4 = open hand = Z (recommended) · yes, 5 = open hand = hold | **no, 4 = open hand = Z** |

### 3.8 What happened while building the finger modes

- First the AI checked its own guess against the code: `mapping.py` used the offset from the image centre
  (`x - 0.5`, `y - 0.5`), so any hand more than 10 % off-centre drove the robot without end. Guess confirmed.
- Built: `/palm_fingers` in the detector (and the mode plus anchor line in the camera window), new pure functions in
  `mapping.py` (mode table, stability filter, anchor → velocity on one axis; 6 tests), the node rewritten with
  reset (trajectory controller → MoveIt to the start pose → back to Servo's controller), a new fake-hand sequence.
- Headless run worked on the first try: each finger count moved only its axis (about 10.5 cm in 2 s), the hand at its
  anchor stood still, the fist held, one finger drove back to the exact start position. Small run-on of 7–12 mm when
  switching gestures, from the 4-frame filter.
- One lint error (a line too long), fixed. All colcon tests pass.

### 3.9 Live result

I ran the three windows again from scratch. My words: "funktioniert, video ist aufgenommen" (works, video recorded).
The AI cut the recording into `docs/demo_teleop.gif` with the same script as before (new `teleop` mode in
`scripts/make_demo_clips.py`, face pixelated) and checked the frames: two fingers moved the arm along X, one finger
sent it back to the start pose, three fingers switched to Y. Not covered by the GIF: the pillar stop with a real hand.
