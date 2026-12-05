# Checks arms, calibration and both cameras before recording. Never moves the arm.
. "$PSScriptRoot\_common.ps1"
& $Python "$PSScriptRoot\check_setup.py" --follower $FollowerPort --leader $LeaderPort `
    --follower-id $FollowerId --leader-id $LeaderId --calibration-dir $CalibrationDir `
    --overhead $OverheadSerial --wrist $WristUrl --wrist-rotation $WristRotation `
    --out "$PSScriptRoot\check_setup.jpg"
