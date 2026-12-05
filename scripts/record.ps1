# Records teleoperated demos: follower state + leader actions, overhead D435 (color, depth,
# both infrared) and the wrist Pi camera, at 15 fps. Nothing is uploaded.
# THE FOLLOWER MOVES to copy the leader as soon as it connects: start with both arms in the same pose.
#
#   New dataset:    .\record.ps1 -Name eraser_picam_v1 -Episodes 10
#   Add to it:      .\record.ps1 -Name eraser_picam_v1 -Episodes 20 -Resume
#   Watch cameras:  add -Show
#
# Keys (click the terminal first): n = end this step, r = redo this demo, q = stop.
param(
    [Parameter(Mandatory = $true)][string]$Name,
    [int]$Episodes = 10,
    [switch]$Resume,
    [switch]$Show,
    [string]$TaskText,
    [int]$EpisodeSeconds = 60,
    [int]$ResetSeconds = 120
)
. "$PSScriptRoot\_common.ps1"
if (-not $TaskText) { $TaskText = $Task }
$data = Join-Path $DataRoot $Name
if ($Resume -and -not (Test-Path $data)) { Write-Host "No dataset at $data. Leave out -Resume to start a new one."; exit 1 }
if (-not $Resume -and (Test-Path $data)) { Write-Host "$data already exists. Add -Resume, or pick a new -Name."; exit 1 }
New-Item -ItemType Directory -Force $DataRoot | Out-Null

$cmd = @("-m", "lerobot.scripts.lerobot_record") + (Get-ArmArgs) + @(
    "--robot.cameras=$(Get-Cameras -AllStreams)",
    "--dataset.repo_id=local/$Name", "--dataset.no_stamp=true", "--dataset.root=$data",
    "--dataset.single_task=$TaskText", "--dataset.fps=15",
    "--dataset.num_episodes=$Episodes", "--dataset.episode_time_s=$EpisodeSeconds",
    "--dataset.reset_time_s=$ResetSeconds", "--dataset.video=false", "--dataset.push_to_hub=false",
    "--display_data=$(([string]$Show.IsPresent).ToLower())", "--play_sounds=true"
)
if ($Resume) { $cmd += "--resume=true" }
& $Python @cmd
