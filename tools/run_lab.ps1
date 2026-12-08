param(
    [string]$Python = ".venv/Scripts/python.exe",
    [string]$Model = "out/base-model",
    [int]$Limit = 20,
    [int]$Batch = 1,
    [switch]$SkipTrain
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:PYTHONIOENCODING = "utf-8"
$env:HF_HUB_OFFLINE = "1"
$env:USE_HUB_KERNELS = "NO"
$env:OMP_NUM_THREADS = "6"
$env:MKL_NUM_THREADS = "6"

function Invoke-LabStep {
    param([string]$Log, [string[]]$Arguments)
    # Python owns redirection: Windows PowerShell 5 treats native stderr progress as a terminating error.
    & $Python tools/run_logged.py $Log @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Step failed (exit $LASTEXITCODE): $Log"
    }
}

if (-not $SkipTrain) {
    Invoke-LabStep -Log "results/train_console.txt" -Arguments @(
        "steps/2_train.py", "--model", $Model, "--batch", "$Batch", "--selective-loss", "--precision", "fp32")
}
Copy-Item "adapters/n21-lora/train_meta.json" "results/train_meta.json" -Force
Invoke-LabStep -Log "results/compare_console.txt" -Arguments @(
    "steps/3_compare.py", "--model", $Model, "--adapter", "adapters/n21-lora", "--limit", "$Limit", "--k", "3", "--batch", "$Batch")
Invoke-LabStep -Log "results/export_console.txt" -Arguments @(
    "steps/4_export.py", "--model", $Model, "--adapter", "adapters/n21-lora", "--limit", "$Limit", "--k", "3")
Invoke-LabStep -Log "results/integrity_console.txt" -Arguments @("tools/check_results.py")
Invoke-LabStep -Log "results/finalize_console.txt" -Arguments @("tools/finalize_submission.py")
Invoke-LabStep -Log "results/verify_console.txt" -Arguments @("verify.py")
