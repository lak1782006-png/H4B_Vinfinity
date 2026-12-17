<#
.SYNOPSIS
    Bridge script allowing Antigravity (or local terminal) to inspect and drive Kiro CLI non-interactively.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\kiro_bridge.ps1 -Status
    powershell -ExecutionPolicy Bypass -File scripts\kiro_bridge.ps1 -ReadOnly -Model claude-opus-5.5 -Prompt "Red-team audit src/core"
    powershell -ExecutionPolicy Bypass -File scripts\kiro_bridge.ps1 -Model claude-sonnet-5.5 -PromptFile scratch\task.txt -TrustTools "fs_read,fs_write,grep,glob"
#>

[CmdletBinding()]
param(
    [switch]$Status,
    [string]$Prompt,
    [string]$PromptFile,
    [string]$Model = "claude-opus-5.5",
    [string]$Effort = "high",
    [string]$TrustTools = "fs_read,grep,glob",
    [switch]$ReadOnly,
    [string]$WorkingDir = "",
    [switch]$UseWsl
)

$ErrorActionPreference = "Stop"
$ScriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
$RepoRoot = Split-Path -Parent $ScriptDir
if ([string]::IsNullOrWhiteSpace($WorkingDir)) {
    $WorkingDir = $RepoRoot
}
$LogDir = Join-Path $RepoRoot "logs\kiro"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Find-KiroBinary {
    $candidates = @("kiro-cli", "kiro")
    foreach ($name in $candidates) {
        try {
            $cmd = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($cmd) { return $cmd.Source }
        } catch {
            # Ignore PATH entries inaccessible in restricted environments
        }
    }

    $knownPaths = @(
        "$env:LOCALAPPDATA\Kiro-Cli\kiro-cli.exe",
        "$env:USERPROFILE\.local\bin\kiro-cli.exe",
        "$env:USERPROFILE\.local\bin\kiro.exe",
        "$env:LOCALAPPDATA\Programs\Kiro\kiro-cli.exe",
        "$env:LOCALAPPDATA\Programs\Kiro\bin\kiro-cli.exe",
        "$env:LOCALAPPDATA\Programs\kiro\Kiro.exe",
        "$env:USERPROFILE\Downloads\kiro-cli.exe"
    )
    foreach ($p in $knownPaths) {
        try {
            if (Test-Path $p -ErrorAction SilentlyContinue) { return $p }
        } catch {
            # Ignore paths inaccessible in restricted environments
        }
    }
    return $null
}

function Get-MaskedKeyStatus {
    if ([string]::IsNullOrWhiteSpace($env:KIRO_API_KEY)) {
        return "MISSING (chua dat bien moi truong KIRO_API_KEY)"
    }
    $len = $env:KIRO_API_KEY.Length
    if ($len -le 8) { return "SET (length=$len)" }
    $prefix = $env:KIRO_API_KEY.Substring(0, 4)
    $suffix = $env:KIRO_API_KEY.Substring($len - 4, 4)
    return "SET ($prefix...$suffix)"
}

if ($Status) {
    Write-Host "=== KIRO CLI BRIDGE STATUS ==="
    Write-Host "WorkingDir   : $WorkingDir"
    Write-Host "KIRO_API_KEY : $(Get-MaskedKeyStatus)"

    if ($UseWsl) {
        Write-Host "Mode         : WSL"
        try {
            $wslBin = wsl bash -lc "command -v kiro-cli || command -v kiro || true" 2>&1
            Write-Host "WSL Binary   : $wslBin"
            if ($wslBin -and ($wslBin -notmatch "Access is denied")) {
                $ver = wsl bash -lc "kiro-cli --version 2>&1 || true"
                Write-Host "WSL Version  : $ver"
            }
        } catch {
            Write-Host "WSL Error    : $($_.Exception.Message)"
        }
    } else {
        $bin = Find-KiroBinary
        if ($bin) {
            Write-Host "Binary Found : $bin"
            try {
                $ver = & $bin --version 2>&1
                Write-Host "Version      : $ver"
            } catch {
                Write-Host "Version Check: $($_.Exception.Message)"
            }
            try {
                $authOut = & $bin whoami 2>&1
                Write-Host "Auth Check   : $authOut"
            } catch {
                Write-Host "Auth Check   : (chua dang nhap hoac khong ho tro lenh whoami)"
            }
        } else {
            Write-Host "Binary Found : NOT FOUND on Windows PATH or standard folders."
            Write-Host "Huong dan    :"
            Write-Host "  1. Cai dat Kiro CLI / them thu muc chua kiro-cli.exe vao PATH (hoac dat trong %USERPROFILE%\.local\bin\)."
            Write-Host "  2. Neu cai trong WSL (Ubuntu), chay lai voi co -UseWsl tu terminal ngoai sandbox."
            Write-Host "  3. Sau khi nhan email cap license tu BTC Hack4Biz (lak1782006@gmail.com), dang nhap bang 'kiro-cli login' hoac dat `$env:KIRO_API_KEY."
        }
    }
    exit 0
}

$promptText = $Prompt
if ($PromptFile) {
    if (-not (Test-Path $PromptFile)) {
        Write-Error "PromptFile not found: $PromptFile"
        exit 1
    }
    $promptText = Get-Content -Raw -Encoding UTF8 -Path $PromptFile
}

if ([string]::IsNullOrWhiteSpace($promptText)) {
    Write-Error "Provide -Status, -Prompt '...', or -PromptFile <path>."
    exit 1
}

$effectiveTools = if ($ReadOnly) { "fs_read,grep,glob" } else { $TrustTools }
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logFile = Join-Path $LogDir "kiro_$stamp.log"

Push-Location $WorkingDir
try {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        if ($UseWsl) {
            Write-Host "Running Kiro CLI via WSL (model=$Model, effort=$Effort, tools=$effectiveTools, log=$logFile)..."
            $output = $promptText | wsl bash -lc "kiro-cli chat --no-interactive --trust-workspace --model $Model --effort $Effort --trust-tools=$effectiveTools" 2>&1
        } else {
            $bin = Find-KiroBinary
            if (-not $bin) {
                Write-Error "kiro-cli not found on Windows. Run with -Status for setup steps, or pass -UseWsl if installed in WSL."
                exit 2
            }
            Write-Host "Running Kiro CLI ($bin | model=$Model | effort=$Effort | tools=$effectiveTools)..."
            $output = $promptText | & $bin chat --no-interactive --trust-workspace --model $Model --effort $Effort "--trust-tools=$effectiveTools" 2>&1
        }
        $exitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevPref
    }

    $output | ForEach-Object { "$_" } | Tee-Object -FilePath $logFile
    exit $exitCode
} finally {
    Pop-Location
}
