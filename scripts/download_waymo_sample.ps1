param(
    [string]$OutputDir = "data/raw",
    [string]$Version = "waymo_open_dataset_motion_v_1_2_0",
    [ValidateSet("validation", "training")]
    [string]$Split = "training",
    [int]$Shard = 0
)

$ErrorActionPreference = "Stop"

function Test-CommandExists {
    param([string]$Name)
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function Find-CloudSdkCommand {
    param([string]$Name)
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }

    $candidates = @(
        "C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\$Name.cmd",
        "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin\$Name.cmd"
    )
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }
    return $null
}

$gcloud = Find-CloudSdkCommand "gcloud"
$gsutil = Find-CloudSdkCommand "gsutil"

if (-not $gcloud) {
    Write-Host "Google Cloud SDK (gcloud) was not found."
    Write-Host "Install it, open a new PowerShell, then rerun:"
    Write-Host "  winget install --id Google.CloudSDK -e"
    exit 1
}

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$out = Join-Path $root $OutputDir
New-Item -ItemType Directory -Force -Path $out | Out-Null

if ($Split -eq "validation") {
    $folder = "validation"
    $file = "validation.tfrecord-{0:D5}-of-00150" -f $Shard
} else {
    $folder = "training_20s"
    $file = "training_20s.tfrecord-{0:D5}-of-01000" -f $Shard
}

$uri = "gs://$Version/uncompressed/scenario/$folder/$file"
$dest = Join-Path $out $file

Write-Host "If you have not accepted the Waymo license yet, visit:"
Write-Host "  https://waymo.com/open/download/"
Write-Host ""
Write-Host "Using gcloud:"
Write-Host "  $gcloud"
Write-Host ""
Write-Host "Starting Google account authentication."
& $gcloud auth login

Write-Host ""
Write-Host "Downloading:"
Write-Host "  $uri"

try {
    if ($gsutil) {
        & $gsutil cp $uri $dest
    } else {
        & $gcloud storage cp $uri $dest
    }
} catch {
    Write-Host ""
    Write-Host "Download failed."
    Write-Host "Most common causes:"
    Write-Host "  1. The Waymo license was not accepted for this Google account."
    Write-Host "  2. The requested version/split/shard is unavailable."
    Write-Host "  3. Google Cloud auth has expired."
    throw
}

if (-not (Test-Path -LiteralPath $dest)) {
    Write-Host ""
    Write-Host "Download failed: destination file was not created."
    exit 1
}

Write-Host ""
Write-Host "Download complete:"
Write-Host "  $dest"
Write-Host ""
Write-Host "Verify with:"
Write-Host "  python scripts\check_waymo_tfrecord.py --input `"data/raw/*.tfrecord*`""
