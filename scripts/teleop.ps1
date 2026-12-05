# Practice driving and check the camera views in the Rerun viewer. Records nothing.
# THE FOLLOWER MOVES to copy the leader. Ctrl+C stops it (the follower then goes limp, so fold it first).
#   .\teleop.ps1          color views only
#   .\teleop.ps1 -All     also depth and infrared from the overhead camera
param([switch]$All)
. "$PSScriptRoot\_common.ps1"
$cmd = @("-m", "lerobot.scripts.lerobot_teleoperate") + (Get-ArmArgs) + @(
    "--robot.cameras=$(Get-Cameras -AllStreams:$All)", "--display_data=true", "--fps=15"
)
& $Python @cmd
