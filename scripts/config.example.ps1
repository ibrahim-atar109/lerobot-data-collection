# Per-computer settings for the collection scripts.
# Copy this file to config.ps1 in the same folder and edit it. config.ps1 is not committed.

# Python that has LeRobot + these overrides installed: "python" inside an activated
# conda env, or the full path to a venv's python.exe.
$Python = "python"

# Serial ports: run `python -m lerobot.scripts.lerobot_find_port`, or look in Device Manager.
$FollowerPort = "COM10"   # 12 V arm with the cameras
$LeaderPort   = "COM11"   # 5 V arm you hold

# Calibration names and folder. The default is the repo's calibration\ folder, which holds the
# team arms' committed calibration (<id>.json per arm). Leave it unless you use different arms.
$FollowerId = "my_awesome_follower_arm"
$LeaderId   = "my_awesome_leader_arm"
$CalibrationDir = "$PSScriptRoot\..\calibration"

# Overhead RealSense D435: `python -m lerobot.scripts.lerobot_find_cameras realsense`
$OverheadSerial = "828112073326"

# Wrist Pi camera stream. The .local name is looked up each time, so a changed IP is fine.
$WristUrl = "rtsp://feet.local:8554/cam"
# 90 turns the sideways Pi image upright (output 480 wide x 640 tall). Use 0 if your camera is mounted level.
$WristRotation = 90

# Where datasets are saved. Each dataset is a folder named after -Name.
$DataRoot = "$PSScriptRoot\..\datasets"

# Default task text. Keep it identical for every demo of the same task.
$Task = "Pick up the whiteboard eraser"
