# Checks a recorded dataset: files, frozen streams, slow or failed demos; saves review.jpg.
#   .\check_dataset.ps1 -Name eraser_picam_v1            all demos
#   .\check_dataset.ps1 -Name eraser_picam_v1 -From 20   only demo 20 onwards (faster)
param([Parameter(Mandatory = $true)][string]$Name, [int]$From = 0)
. "$PSScriptRoot\_common.ps1"
& $Python "$PSScriptRoot\check_dataset.py" (Join-Path $DataRoot $Name) --from $From
