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
