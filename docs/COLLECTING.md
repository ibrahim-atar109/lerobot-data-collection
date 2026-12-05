# Collecting SO-101 demos

How to record good teleoperated demos with the scripts in `scripts/`. The goal is one skill learned well, for example **"Pick up the whiteboard eraser"**, from anywhere the arm can reach. Add a second skill only after the first works.

## Setup on a new computer (once)

1. Install LeRobot with these overrides (see the main README).
2. Copy `scripts\config.example.ps1` to `scripts\config.ps1` and edit it: Python path, COM ports, overhead camera serial, wrist camera URL, and where datasets go. `config.ps1` stays on your computer; it is not committed.
3. **Don't recalibrate.** The team arms' calibration is committed in `calibration\`, and the scripts use it by default. `check_setup.ps1` confirms the motors match it. If you do recalibrate, follow `calibration\README.md` and commit the new file.
4. If the Pi cameras are on a separate network switch, plug it into this computer. If Tailscale or another VPN is on and the camera can't be found, turn it off.

Run everything from the `scripts` folder: `cd` into it first (for example `cd C:\path\to\lerobot-data-collection\scripts`). From any other folder, `.\record.ps1` reports that the file "does not exist"; use the full path instead. If Windows refuses to run scripts, put `powershell -ExecutionPolicy Bypass -File` in front, for example `powershell -ExecutionPolicy Bypass -File .\check_setup.ps1`. This works from Command Prompt too.

## Before each session

1. **Power on:** follower (12 V), leader (5 V), the camera network switch. Give the Pi about a minute to boot.
2. **Check everything, without moving the arm:**

   ```powershell
   .\check_setup.ps1
   ```

   It checks both arms answer, their calibration is intact, the overhead camera is on USB 3 at 15 fps, and the wrist stream works. It ends with **ALL GOOD** or a list of problems, and saves `check_setup.jpg` showing both views. Look at the picture: only the follower, the table and the object should be in the overhead view.
3. **Clear the arm's path.** Cables and anything not part of this session's demos go out of view.
4. **Put both arms in the same folded pose, gripper closed.** When a script connects, the follower jumps to wherever the leader is.
5. Stand clear, with a hand near the follower's power.

## Commands

| What | Command |
|---|---|
| Practice driving and watch the cameras (records nothing) | `.\teleop.ps1` (add `-All` for depth and infrared) |
| Start a dataset | `.\record.ps1 -Name eraser_picam_v1 -Episodes 12` |
| Add to it | `.\record.ps1 -Name eraser_picam_v1 -Episodes 22 -Resume` |
| Watch the cameras while recording | add `-Show` |
| A different task | add `-TaskText "Put the whiteboard eraser on the target"` and use a new `-Name` |
| Check what you recorded | `.\check_dataset.ps1 -Name eraser_picam_v1` (add `-From 40` to check only demo 40 on) |
| Live joint readout of one arm (for calibrating) | `.\arm_live.ps1 -Arm leader` |

Recording saves every overhead stream (color, depth, both infrared) and the wrist camera at 15 fps, on this computer only. Nothing is uploaded.

### Keys while recording

Click the terminal first (not the Rerun window).

| Key | What it does |
|---|---|
| **n** or Right arrow | End this step: finish the demo, or end the reset and save |
| **r** or Left arrow | Throw this demo away and redo it. Press it during the demo or the reset after it, before it saves |
| **q** or Esc | Stop. Best pressed during the reset after a good demo, which saves that demo. Don't use Ctrl+C, and don't close the window while it saves |

**The last demo of a run has no reset after it,** so it saves as soon as it ends and r is too late. Ask for a few more demos than you want, and press q during a reset when you have enough.

### One demo, start to finish

1. A voice says **"Recording episode N"**. **Start moving right away.**
2. Reach, grasp, lift about 10 cm, hold still 1 second. Aim for **5-10 seconds**.
3. Press **n**. The voice says "Reset the environment".
4. During the reset, still driving with the leader: put the object down, open the gripper, return to the **folded start pose with the gripper closed**. Place the object at the next spot, then move your hands out of view.
5. Press **n**. It saves for about 15 seconds. **Hold the leader still until the voice speaks**, because the follower jumps to the leader when the next demo starts.

A demo takes about a minute in all, so 100 is roughly 2 hours plus breaks.

## What to collect

| Question | Answer |
|---|---|
| How many? | **100 good demos** per task, plus 10 test spots you never record. |
| Where? | **20 spots x 5 demos each**, spread across everywhere the arm can comfortably reach. This matters most. |
| Object? | One object. Other objects nearby in about 20 of the demos, never a second copy or something that looks like it. |
| Start pose? | Folded, gripper closed, in about 70. Another pose (raised, turned, gripper partly open) in about 30. |
| End? | **Object lifted about 10 cm and held still for 1 second. Stop there.** Don't drive back home. |
| Putting it down? | A separate dataset with its own task text and `-Name`. Never mix endings under the same task text. |

### Spots and angles

Mark a 5 x 4 grid of spots with small tape marks (remove them before recording) or a paper template you take away. Drive to each in `teleop.ps1` first; skip spots you can't reach smoothly. Visit spots in **random order**. At each, vary the object: straight, turned about 30 degrees each way, turned 90 degrees, and nudged 2-4 cm off the mark.

### Variety, out of 100

| Change | Demos |
|---|---|
| Different start pose | 30 |
| 1-2 other objects on the table, moved every few demos | 20 |
| Cables or background moved | 20 |
| Recovery: start 2-4 cm beside the object, then correct and grasp | 10 |
| Another time of day / lighting | 1-2 sessions |

These overlap. Keep the first 20 plain. **Never move the camera mounts, the robot base or the table** to add variety.

## How to drive

- **Wrist roll:** start near 0 every time, and always roll the **same direction** as you reach, so the wrist camera ends up in the same place at every grasp. Don't force it past a hard stop.
- **Same approach every time:** open the gripper on the way, come in from above, line up, close, lift straight up.
- **Smooth, no pauses midway.**
- **Squeeze gently:** close until it's held, then stop. Squeezing hard overloads the gripper motor.
- **Watch the camera views, not just the object:** the model only sees those.
- **Keep hands, the leader arm, sleeves and faces out of both views,** including the wrist camera, which faces the room when folded.
- **Redo (r)** if you knock the object, miss, drop it, pause, or bump something.
- Take a break every 20 demos.

## After each session

Run `.\check_dataset.ps1 -Name <name>` and open `review.jpg` in the dataset folder. It flags demos that:

| Flag | Usually means |
|---|---|
| waited > 1.5 s | slow start (trimmed before training; fine) |
| long | > 15 s, hesitating |
| ended at start pose | probably failed |
| squeezed hard | grip more gently |
| ended with gripper open | dropped it |
| arms not matched at start | the follower jumped; match the arms before starting |
| frozen frames | a camera stalled; check its cable or the switch |

Note the numbers of bad demos for whoever trains. They can be removed later with `lerobot-edit-dataset --operation.type delete_episodes`.

## Troubleshooting

| Problem | Fix |
|---|---|
| "already exists" | Add `-Resume`, or use a new `-Name` |
| Asks to calibrate | Press Ctrl+C. Check the calibration folder and ids in `config.ps1`. Recalibrate only if the arm was rebuilt |
| Wrist camera won't connect | Is the switch powered? Wait a minute after power-up. Turn off Tailscale/VPN. Check `http://feet.local:8889/cam` in a browser |
| Overhead camera not found / "frame didn't arrive" | USB 3 cable and port; replug; close other camera apps |
| "Overload error" on motor 6 | Squeezed too hard. Power off the follower for 10 s. Finished demos are saved |
| "There is no status packet" | Power off, reseat that motor's cables, retry |
| "running slower than target FPS" repeatedly | Close other programs; try without `-Show` |
| COM port not found | Check Device Manager and `config.ps1` |
| "The argument '.\record.ps1' ... does not exist" | You're not in the `scripts` folder. `cd` into it, or give the full path to the script |
| The follower's wrist or base sits turned relative to the leader | The calibration middle pose didn't match. With both arms in the same pose, `check_setup.ps1` shows the difference per joint; recalibrate that arm with the other arm's pose copied exactly (`arm_live.ps1` helps) |
