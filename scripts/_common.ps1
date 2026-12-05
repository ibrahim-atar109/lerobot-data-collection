# Shared setup for the collection scripts. Not run on its own.
$ErrorActionPreference = "Stop"
$config = Join-Path $PSScriptRoot "config.ps1"
if (-not (Test-Path $config)) {
    Write-Host "Missing $config. Copy config.example.ps1 to config.ps1 and edit it." -ForegroundColor Red
    exit 1
}
. $config
$env:PYTHONUTF8 = "1"
# rerun (the live viewer) is installed next to python; make sure it can be found.
$pyDir = Split-Path (Get-Command $Python).Source -Parent
$env:PATH = "$pyDir;$pyDir\Scripts;$env:PATH"

function Get-Cameras([switch]$AllStreams) {
    $overhead = "width: 640, height: 480, fps: 15, warmup_s: 4, use_rgb: true"
    if ($AllStreams) { $overhead += ", use_depth: true, use_ir_left: true, use_ir_right: true" }
    $wh = if ($WristRotation -in 90, -90, 270) { "width: 480, height: 640" } else { "width: 640, height: 480" }
    "{d435: {type: intelrealsense, serial_number_or_name: '$OverheadSerial', $overhead}, " +
    "wrist: {type: opencv, index_or_path: '$WristUrl', $wh, fps: 15, warmup_s: 2, rotation: $WristRotation}}"
}

function Get-ArmArgs {
    @(
        "--robot.type=so101_follower", "--robot.port=$FollowerPort", "--robot.id=$FollowerId",
        "--robot.calibration_dir=$CalibrationDir", "--robot.use_degrees=true",
        "--teleop.type=so101_leader", "--teleop.port=$LeaderPort", "--teleop.id=$LeaderId",
        "--teleop.calibration_dir=$CalibrationDir", "--teleop.use_degrees=true"
    )
}
