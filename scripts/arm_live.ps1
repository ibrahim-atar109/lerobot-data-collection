# Live joint readout of one arm (read only, never powers a motor). Ctrl+C stops it.
# Use while calibrating the OTHER arm: pose this arm where every joint reads about 0
# (gripper about 50), then put the arm being calibrated in exactly the same pose.
#   .\arm_live.ps1 -Arm leader      or      .\arm_live.ps1 -Arm follower
param([ValidateSet("leader", "follower")][string]$Arm = "leader")
. "$PSScriptRoot\_common.ps1"
$port = if ($Arm -eq "leader") { $LeaderPort } else { $FollowerPort }
$id = if ($Arm -eq "leader") { $LeaderId } else { $FollowerId }
& $Python -c @"
import json, time, scservo_sdk as scs
cal = json.load(open(r'$CalibrationDir\$id.json'))
names = ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll', 'gripper']
port = scs.PortHandler('$port'); port.openPort(); port.setBaudRate(1000000); bus = scs.PacketHandler(0)
print('$($Arm.ToUpper())  ' + '  '.join(f'{n[:11]:>11s}' for n in names))
try:
    while True:
        vals = []
        for n in names:
            c = cal[n]; raw, err, _ = bus.read2ByteTxRx(port, c['id'], 56)
            if err: vals.append('         --'); continue
            v = (raw - c['range_min']) / (c['range_max'] - c['range_min']) * 100 if n == 'gripper' else (raw - (c['range_min'] + c['range_max']) / 2) * 360 / 4095
            vals.append(f'{v:11.1f}')
        print('\r          ' + '  '.join(vals), end='', flush=True); time.sleep(0.1)
except KeyboardInterrupt:
    print()
finally:
    port.closePort()
"@
