# Arm calibration

Calibration for the team's SO-101 pair. The collection scripts use this folder by default
(`$CalibrationDir` in `scripts\config.ps1`), so everyone records with the same numbers.

| File | Arm | Port on the collection PC |
|---|---|---|
| `my_awesome_follower_arm.json` | Follower (12 V, cameras) | COM10 |
| `my_awesome_leader_arm.json` | Leader (5 V, handle) | COM11 |

These match one physical pair of arms. Another pair needs its own calibration and ids.

## Keep the files and the motors in step

Each motor also stores its calibration. `scripts\check_setup.ps1` reports a problem if a motor
differs from its file. To write a file's values into the motors, run lerobot-calibrate for
that arm and **press ENTER without typing c**.

## After recalibrating

`lerobot-calibrate` writes the new file into this folder. Then:

1. Fold both arms the same way and run `scripts\check_setup.ps1`. Every joint should agree
   within a few degrees (the base currently differs by about 10 degrees, which is harmless).
2. Commit the changed file so everyone gets it, and note why in the commit message.
3. Start a new dataset: demos recorded before and after a recalibration don't share the same
   joint numbers.

History: both arms were recalibrated on 2026-12-05 after the follower got a new gripper and a
Pi wrist camera; the follower's wrist roll zero was then shifted 86 degrees to match the leader.
