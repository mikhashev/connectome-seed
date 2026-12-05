<#
start_night.ps1 -- start the overnight flyvis wave DETACHED and follow its progress log in this window.

  Closing this window (or Ctrl+C) stops only the follower; the runs continue.
  To stop the runs:   taskkill /T /F /PID (Get-Content <night>\wave_<tag>.pid)
  To re-attach later: start_night.ps1 -FollowOnly [-Tag <tag>]

Parameters
  -DryRun          print the launcher command and the launcher's own --dry listing; start nothing
  -FollowOnly      do not launch; only follow an existing wave_<tag>.progress.log
  -Tag / -Ensemble / -Seeds / -NIters / -Rungs / -ProgressEvery   launcher overrides (defaults = the night run)
  -Seeds "0,1,2,3,4,5"  comma list and/or ranges ("0-5"); the replicate 0' (id <ENS>/900) runs right after seed 0
                   unless -NoReplicate is given
  -NoReplicate     omit --replicate from the launcher args: no run 0' (id <ENS>/900) is queued
  -ReplicateOf "3" comma list of seeds S; each adds --replicate-of S to the launcher (run S', id
                   <ENS>/9<S:02d>, tag rep); independent of -NoReplicate, which only controls run 0'
  -ReplicateTag T  tag for those replicate jobs instead of the built-in "rep"; omitted = "rep",
                   which is what nights 1-5 used
  -Deterministic   do NOT pass --no-determinism: the runs train with cudnn.deterministic and
                   torch.use_deterministic_algorithms ON. Omitted = --no-determinism, exactly as
                   nights 1-5 ran. Measured cost on this machine: about 3.3x the s/iter
                   (docs/briefs/2026-09-20-night6-deterministic-pairs.md)
  -StopAfterIter K stop each run right after the rung hook of completed iteration K (K must be one
                   of -Rungs and < -NIters); omitted = 0 = not passed, -NIters alone is the horizon
  -Extent N        flyvis hexagonal extent (default 15 = the flyvis default). When not 15 BOTH Hydra overrides are
                   passed: network.connectome.extent=N (config/network/connectome/connectome.yaml) and
                   task.dataset.boxfilter.extent=N (config/task/task.yaml) -- the task rendering does not
                   follow the network extent by itself
  -ConnectomeFile P optional path to a connectome JSON passed via --override network.connectome.file=<P>
                   (verified to exist unless -PreflightOnly or -FollowOnly is set)
  -Manifest P      optional path to mutant manifest.json (verified before launch and passed via --manifest)
  -MutantId M      optional expected mutant_id inside -Manifest (passed via --mutant-id)
  -ExpectConnectomeSha256 H optional expected sha256_raw of resolved connectome JSON
  -AllowUnverifiedConnectome opt out of required -MutantId/-ExpectConnectomeSha256 on ad-hoc dry tests
  -TorchThreads N  optional positive integer capping torch/OMP/MKL threads per run (passed via --torch-threads)
  -Override S      optional extra Hydra key=value strings (comma-separated string under powershell -File or string[] in PS)
  -FollowSeconds N stop following after N seconds (0 = follow until WAVE DONE / Ctrl+C / window closed)
  -MinFreeVramMiB N refuse launch if GPU free VRAM is below N MiB (default 4096; 0 skips VRAM check)
  -MinFreeRamMiB N  refuse launch if host free RAM is below N MiB (default 4096; 0 skips RAM check)
  -MinFreeDiskGiB N refuse launch if target drive free space is below N GiB (default 5; 0 skips disk check)
  -SkipPreflight   skip pending-reboot and resource-headroom preflight checks
  -PreflightOnly   run preflight checks and exit without printing config or launching
  -PreflightRebootKeys K comma-separated registry/path list overriding default RebootRequired/RebootPending keys (testing)
  -MockFreeVramMiB N mock free VRAM MiB for preflight testing (< 0 queries nvidia-smi)
  -MockFreeRamMiB N  mock free RAM MiB for preflight testing (< 0 queries Win32_OperatingSystem)
  -MockFreeDiskGiB N mock free disk GiB for preflight testing (< 0 queries DriveInfo)

Windows PowerShell 5.1 compatible (no &&, no ??, no ternary).
#>
[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$FollowOnly,
    [switch]$NoReplicate,
    [string]$ReplicateOf = "",
    [string]$ReplicateTag = "",
    [switch]$Deterministic,
    [int]$StopAfterIter = 0,
    [string]$Tag = "night1",
    [string]$Ensemble = "9991",
    [string]$Seeds = "0",
    [int]$NIters = 250000,
    [string]$Rungs = "1000,5000,25000,250000",
    [int]$ProgressEvery = 100,
    [int]$Extent = 15,
    [string]$ConnectomeFile = "",
    [string]$Manifest = "",
    [string]$MutantId = "",
    [string]$ExpectConnectomeSha256 = "",
    [switch]$AllowUnverifiedConnectome,
    [int]$TorchThreads = 0,
    [string[]]$Override = @(),
    [int]$FollowSeconds = 0,
    [int]$MinFreeVramMiB = 4096,
    [int]$MinFreeRamMiB = 4096,
    [int]$MinFreeDiskGiB = 5,
    [switch]$SkipPreflight,
    [switch]$PreflightOnly,
    [string]$PreflightRebootKeys = "",
    [int]$MockFreeVramMiB = -1,
    [int]$MockFreeRamMiB = -1,
    [int]$MockFreeDiskGiB = -1
)

$ErrorActionPreference = "Stop"

function Test-NightPreflight {
    $rebootKeys = @()
    if ($PreflightRebootKeys -ne "") {
        foreach ($part in ($PreflightRebootKeys -split ',')) {
            $k = $part.Trim()
            if ($k -ne "") { $rebootKeys += $k }
        }
    } else {
        $rebootKeys = @(
            "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired",
            "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending"
        )
    }
    foreach ($k in $rebootKeys) {
        if (Test-Path -LiteralPath $k) {
            throw ("PREFLIGHT REFUSED (item #17): pending Windows reboot key present: " + $k)
        }
    }

    $freeVramStr = "skipped"
    if ($MinFreeVramMiB -gt 0) {
        $freeVals = @()
        if ($MockFreeVramMiB -ge 0) {
            $freeVals += $MockFreeVramMiB
        } else {
            $smiOut = & nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>&1
            if ($LASTEXITCODE -ne 0) {
                throw ("PREFLIGHT REFUSED (item #17): nvidia-smi failed during VRAM check: " + ($smiOut -join "; "))
            }
            foreach ($line in $smiOut) {
                $t = ($line | Out-String).Trim()
                if ($t -match '^\d+$') {
                    $freeVals += [int]$t
                }
            }
            if ($freeVals.Count -eq 0) {
                throw "PREFLIGHT REFUSED (item #17): nvidia-smi returned no numeric free VRAM value"
            }
        }
        $maxFree = ($freeVals | Measure-Object -Maximum).Maximum
        if ($maxFree -lt $MinFreeVramMiB) {
            throw ("PREFLIGHT REFUSED (item #17): free VRAM " + $maxFree + " MiB < required " + $MinFreeVramMiB + " MiB")
        }
        $freeVramStr = ($maxFree.ToString() + " MiB")
    }

    $freeRamStr = "skipped"
    if ($MinFreeRamMiB -gt 0) {
        $freeRamMiB = 0
        if ($MockFreeRamMiB -ge 0) {
            $freeRamMiB = $MockFreeRamMiB
        } else {
            $osInfo = Get-CimInstance Win32_OperatingSystem
            $freeRamMiB = [int]([Math]::Floor($osInfo.FreePhysicalMemory / 1024.0))
        }
        if ($freeRamMiB -lt $MinFreeRamMiB) {
            throw ("PREFLIGHT REFUSED (resource headroom): free RAM " + $freeRamMiB + " MiB < required " + $MinFreeRamMiB + " MiB")
        }
        $freeRamStr = ($freeRamMiB.ToString() + " MiB")
    }

    $freeDiskStr = "skipped"
    if ($MinFreeDiskGiB -gt 0) {
        $freeDiskGiB = 0.0
        if ($MockFreeDiskGiB -ge 0) {
            $freeDiskGiB = [double]$MockFreeDiskGiB
        } else {
            $probeDir = $PSScriptRoot
            if ($env:FLYVIS_ROOT_DIR -and (Test-Path -LiteralPath $env:FLYVIS_ROOT_DIR)) {
                $probeDir = $env:FLYVIS_ROOT_DIR
            }
            $driveQual = Split-Path -Qualifier (Resolve-Path -LiteralPath $probeDir).Path
            $driveInfo = [System.IO.DriveInfo]::new($driveQual)
            $freeDiskGiB = [Math]::Round($driveInfo.AvailableFreeSpace / 1GB, 2)
        }
        if ($freeDiskGiB -lt $MinFreeDiskGiB) {
            throw ("PREFLIGHT REFUSED (resource headroom): free disk " + $freeDiskGiB + " GiB < required " + $MinFreeDiskGiB + " GiB")
        }
        $freeDiskStr = ($freeDiskGiB.ToString() + " GiB")
    }
    Write-Output ("[preflight] resources OK: free_vram=" + $freeVramStr + ", free_ram=" + $freeRamStr + ", free_disk=" + $freeDiskStr)
}

if ($PreflightOnly) {
    if (-not $SkipPreflight) {
        Test-NightPreflight
    }
    Write-Output "[PreflightOnly] preflight passed"
    exit 0
}

# ---- paths, relative to this script ----
$night    = $PSScriptRoot
$probe    = Split-Path -Parent $night
$py       = Join-Path $probe ".venv\Scripts\python.exe"
$launcher = Join-Path $night "launch_wave.py"

if (-not $env:FLYVIS_ROOT_DIR) {
    $repoRoot = Split-Path -Parent $probe
    $env:FLYVIS_ROOT_DIR = (Join-Path (Split-Path -Parent $repoRoot) "connectome-seed-data") -replace '\\', '/'
}

$pidFile     = Join-Path $night ("wave_" + $Tag + ".pid")
$progressLog = Join-Path $night ("wave_" + $Tag + ".progress.log")
$launcherLog = Join-Path $night ("wave_" + $Tag + ".launcher.log")
$waveJson    = Join-Path $night ("wave_" + $Tag + ".json")

if (-not (Test-Path $py))       { throw "venv python not found: $py" }
if (-not (Test-Path $launcher)) { throw "launcher not found: $launcher" }

# ---- the launcher command (sequential, detached, determinism OFF unless -Deterministic) ----
# With -Deterministic absent the argument list below is byte-for-byte the one nights 1-5 used;
# the switch only removes --no-determinism, and -StopAfterIter / -ReplicateTag append nothing
# when they are left at their defaults.
$launchArgs = @(
    $launcher,
    "--tag", $Tag,
    "--ensemble", $Ensemble,
    "--seeds", $Seeds,
    "--n-iters", "$NIters",
    "--rungs", $Rungs,
    "--progress-every", "$ProgressEvery",
    "--sequential", "--detach"
)
if (-not $Deterministic) {
    $launchArgs += "--no-determinism"
}
if (-not $NoReplicate) {
    $launchArgs += "--replicate"
}
if ($ReplicateTag -ne "") {
    $launchArgs += @("--replicate-tag", $ReplicateTag)
}
if ($StopAfterIter -gt 0) {
    $launchArgs += @("--stop-after-iter", "$StopAfterIter")
}
$replicateOfSeeds = @()
if ($ReplicateOf -ne "") {
    foreach ($part in ($ReplicateOf -split ',')) {
        $p = $part.Trim()
        if ($p -ne "") {
            $replicateOfSeeds += $p
            $launchArgs += @("--replicate-of", $p)
        }
    }
}
if ($Extent -ne 15) {
    # both keys are required: the connectome extent and the task's boxfilter (rendering) extent are set separately
    $launchArgs += @("--override", ("network.connectome.extent=" + $Extent),
                     "--override", ("task.dataset.boxfilter.extent=" + $Extent))
}
$resolvedConnectomeFile = ""
if ($ConnectomeFile -ne "") {
    if (-not ($PreflightOnly -or $FollowOnly)) {
        if (-not (Test-Path -LiteralPath $ConnectomeFile -PathType Leaf)) {
            Write-Error ("ConnectomeFile not found: " + $ConnectomeFile)
            exit 1
        }
        $resolvedConnectomeFile = (Resolve-Path -LiteralPath $ConnectomeFile).Path
    } else {
        $resolvedConnectomeFile = $ConnectomeFile
    }
    $launchArgs += @("--override", ("network.connectome.file=" + $resolvedConnectomeFile))
}
$resolvedManifest = ""
if ($Manifest -ne "") {
    if (-not ($PreflightOnly -or $FollowOnly)) {
        if (-not (Test-Path -LiteralPath $Manifest -PathType Leaf)) {
            Write-Error ("Manifest not found: " + $Manifest)
            exit 1
        }
        $resolvedManifest = (Resolve-Path -LiteralPath $Manifest).Path
    } else {
        $resolvedManifest = $Manifest
    }
    $launchArgs += @("--manifest", $resolvedManifest)
} elseif ($MutantId -ne "" -and $resolvedConnectomeFile -ne "" -and (-not ($PreflightOnly -or $FollowOnly))) {
    $autoManifest = Join-Path (Split-Path -Parent $resolvedConnectomeFile) "manifest.json"
    if (Test-Path -LiteralPath $autoManifest -PathType Leaf) {
        $resolvedManifest = (Resolve-Path -LiteralPath $autoManifest).Path
        $launchArgs += @("--manifest", $resolvedManifest)
    }
}
if ($MutantId -ne "") {
    $launchArgs += @("--mutant-id", $MutantId)
}
if ($ExpectConnectomeSha256 -ne "") {
    $launchArgs += @("--expect-connectome-sha256", $ExpectConnectomeSha256)
}
if ($AllowUnverifiedConnectome) {
    $launchArgs += "--allow-unverified-connectome"
}
if (($Extent -ne 15 -or $ConnectomeFile -ne "") -and (-not ($PreflightOnly -or $FollowOnly))) {
    if ($MutantId -eq "" -and $ExpectConnectomeSha256 -eq "" -and (-not $AllowUnverifiedConnectome)) {
        Write-Error "Extent != 15 or ConnectomeFile requires -MutantId (including WT) or -ExpectConnectomeSha256 (or -AllowUnverifiedConnectome for ad-hoc dry tests)"
        exit 1
    }
}
if ($TorchThreads -gt 0) {
    $env:OMP_NUM_THREADS = "$TorchThreads"
    $env:MKL_NUM_THREADS = "$TorchThreads"
    $launchArgs += @("--torch-threads", "$TorchThreads")
}
if (($resolvedManifest -ne "" -or $ExpectConnectomeSha256 -ne "") -and (-not ($PreflightOnly -or $FollowOnly))) {
    if ($resolvedConnectomeFile -eq "") {
        Write-Error "ConnectomeFile must be provided when -Manifest or -ExpectConnectomeSha256 is set"
        exit 1
    }
    $env:_SN_NIGHT_DIR = $night
    $env:_SN_CONN_FILE = $resolvedConnectomeFile
    $env:_SN_MANIFEST = $resolvedManifest
    $env:_SN_MUTANT_ID = $MutantId
    $env:_SN_EXPECT_SHA = $ExpectConnectomeSha256
    $verifyCode = @'
import hashlib, os, sys
from pathlib import Path
sys.path.insert(0, os.environ['_SN_NIGHT_DIR'])
from night_checks import verify_connectome_against_manifest
p = Path(os.environ['_SN_CONN_FILE'])
sha = hashlib.sha256(p.read_bytes()).hexdigest()
verify_connectome_against_manifest(
    p, sha,
    manifest_path=os.environ.get('_SN_MANIFEST') or None,
    mutant_id=os.environ.get('_SN_MUTANT_ID') or None,
    expected_sha256=os.environ.get('_SN_EXPECT_SHA') or None,
)
'@
    try {
        & $py -c $verifyCode
        $verifyRc = $LASTEXITCODE
    } finally {
        Remove-Item Env:_SN_NIGHT_DIR, Env:_SN_CONN_FILE, Env:_SN_MANIFEST, Env:_SN_MUTANT_ID, Env:_SN_EXPECT_SHA -ErrorAction SilentlyContinue
    }
    if ($verifyRc -ne 0) {
        Write-Error "Pre-launch connectome manifest/sha256 verification failed"
        exit 1
    }
}
$extraOverrides = @()
foreach ($ov in $Override) {
    if ($ov -ne $null) {
        foreach ($part in ($ov -split ',(?![^\[]*\])')) {
            $trimmedOv = $part.Trim()
            if ($trimmedOv -ne "") {
                $extraOverrides += $trimmedOv
                $launchArgs += @("--override", $trimmedOv)
            }
        }
    }
}
$quoted = @()
foreach ($x in @($py) + $launchArgs) {
    if ($x -match '\s') { $quoted += ('"' + $x + '"') } else { $quoted += $x }
}
$cmdLine = $quoted -join ' '

Write-Output ("FLYVIS_ROOT_DIR = " + $env:FLYVIS_ROOT_DIR)
if ($Extent -eq 15) {
    Write-Output ("extent          : 15 (flyvis default, no override)")
} else {
    Write-Output ("extent          : " + $Extent + "  (overrides network.connectome.extent=" + $Extent + " task.dataset.boxfilter.extent=" + $Extent + ")")
}
$repOfDescs = @()
foreach ($p in $replicateOfSeeds) {
    $rid = $Ensemble + "/9" + ([int]$p).ToString("00")
    $repOfDescs += ("seed " + $p + "' (id " + $rid + ")")
}
$seedsMsg = "seeds           : " + $Seeds
if ($NoReplicate) {
    $seedsMsg += " (no replicate)"
} else {
    $seedsMsg += " + replicate 0' (id " + $Ensemble + "/900, runs right after seed 0)"
}
if ($repOfDescs.Count -gt 0) {
    $seedsMsg += " + replicate-of: " + ($repOfDescs -join ", ")
}
Write-Output $seedsMsg
# Printed only when a night-6 switch is actually used, so a launch without them produces
# exactly the output nights 1-5 produced.
if ($Deterministic) {
    Write-Output ("determinism     : ON (--no-determinism NOT passed; nights 1-5 passed it)")
}
if ($StopAfterIter -gt 0) {
    Write-Output ("stop after iter : " + $StopAfterIter + "  (must be one of --rungs; --n-iters stays " + $NIters + ", so the schedule is the night runs')")
}
if ($ReplicateTag -ne "") {
    Write-Output ("replicate tag   : " + $ReplicateTag + "  (instead of the built-in 'rep')")
}
if ($ConnectomeFile -ne "") {
    Write-Output ("connectome_file : " + $resolvedConnectomeFile + "  (override network.connectome.file=" + $resolvedConnectomeFile + ")")
}
if ($resolvedManifest -ne "") {
    Write-Output ("manifest        : " + $resolvedManifest + $(if ($MutantId -ne "") { "  (mutant_id=" + $MutantId + ")" } else { "" }))
}
if ($TorchThreads -gt 0) {
    Write-Output ("torch_threads   : " + $TorchThreads + "  (OMP/MKL/torch thread cap)")
}
if ($extraOverrides.Count -gt 0) {
    Write-Output ("extra overrides : " + ($extraOverrides -join ", "))
}
Write-Output ("PID file        : " + $pidFile)
Write-Output ("wave progress   : " + $progressLog + "   (START/EXIT + iter/RUNG/CHECKPOINT/DONE of the running job)")
Write-Output ("launcher log    : " + $launcherLog)
Write-Output ("wave record     : " + $waveJson)
Write-Output ("per-run files   : " + $night + "\<tag>_<ENS>-<NNN>.json / .log / .stdout.log")
Write-Output ("Closing this window does not stop the runs; to stop them: taskkill /T /F /PID (Get-Content '" + $pidFile + "')")
Write-Output ("Re-attach later : powershell -ExecutionPolicy Bypass -File '" + $PSCommandPath + "' -FollowOnly -Tag " + $Tag)
Write-Output ""
Write-Output ("command: " + $cmdLine)
Write-Output ""

if ($DryRun) {
    Write-Output "[DryRun] launcher --dry output follows; nothing is started:"
    & $py ($launchArgs + @("--dry"))
    exit $LASTEXITCODE
}

if (-not $FollowOnly) {
    if (-not $SkipPreflight) {
        Test-NightPreflight
    }
    # refuse a double launch of the same tag while its detached launcher is still alive
    if (Test-Path $pidFile) {
        $oldPid = (Get-Content -Path $pidFile | Select-Object -First 1).Trim()
        $old = $null
        if ($oldPid -match '^\d+$') {
            $old = Get-CimInstance Win32_Process -Filter ("ProcessId = " + $oldPid) -ErrorAction SilentlyContinue
        }
        if ($old -ne $null -and $old.CommandLine -like "*launch_wave.py*") {
            throw ("a launcher for tag '" + $Tag + "' is still running (PID " + $oldPid + "): " + $old.CommandLine +
                   " -- use -FollowOnly to watch it, or stop it first")
        }
    }
    & $py $launchArgs
    if ($LASTEXITCODE -ne 0) { throw ("launcher returned exit code " + $LASTEXITCODE) }
    if (-not (Test-Path $pidFile)) { throw ("launcher returned 0 but wrote no PID file: " + $pidFile) }
    Write-Output ("detached launcher PID " + (Get-Content -Path $pidFile) + " (from " + $pidFile + ")")
}

# ---- follow the wave progress log ----
$waitUntil = (Get-Date).AddSeconds(120)
while (-not (Test-Path $progressLog) -and (Get-Date) -lt $waitUntil) { Start-Sleep -Milliseconds 500 }
if (-not (Test-Path $progressLog)) {
    throw ("progress log did not appear within 120 s: " + $progressLog + " -- see " + $launcherLog)
}
Write-Output ("---- following " + $progressLog + " (Ctrl+C / closing the window stops only this view) ----")

if ($FollowSeconds -le 0) {
    # follow forever; leave the pipeline when the launcher writes its WAVE DONE line
    try {
        Get-Content -Path $progressLog -Wait -Tail 20 | ForEach-Object {
            Write-Output $_
            if ($_ -match ' WAVE DONE ') { throw "WAVE_DONE" }
        }
    } catch {
        if ($_.Exception.Message -ne "WAVE_DONE") { throw }
    }
} else {
    # timed follow: poll the file once a second until the deadline or WAVE DONE
    $deadline = (Get-Date).AddSeconds($FollowSeconds)
    $lines = @(Get-Content -Path $progressLog)
    $shown = [Math]::Max(0, $lines.Count - 20)
    $done = $false
    while (-not $done -and (Get-Date) -lt $deadline) {
        $lines = @(Get-Content -Path $progressLog)
        for ($i = $shown; $i -lt $lines.Count; $i++) {
            Write-Output $lines[$i]
            if ($lines[$i] -match ' WAVE DONE ') { $done = $true }
        }
        $shown = $lines.Count
        if (-not $done) { Start-Sleep -Seconds 1 }
    }
    if (-not $done) {
        Write-Output ("---- follow window of " + $FollowSeconds + " s elapsed; the runs continue (re-attach with -FollowOnly) ----")
    }
}
Write-Output "---- follower finished; the detached runs are independent of this window ----"
