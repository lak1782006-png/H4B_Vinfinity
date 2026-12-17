<#
.SYNOPSIS
    Bridge script allowing Antigravity (Orchestrator) to inspect and drive OpenAI Codex CLI non-interactively.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\codex_bridge.ps1 -Status
    powershell -ExecutionPolicy Bypass -File scripts\codex_bridge.ps1 -ReadOnly -Model gpt-6.3-astra -Effort high -Prompt "Audit src/core for math and edge-case bugs"
    powershell -ExecutionPolicy Bypass -File scripts\codex_bridge.ps1 -Sandbox workspace-write -Model gpt-6.3-astra -Effort high -PromptFile scratch\codex_task.txt
#>

[CmdletBinding()]
param(
    [switch]$Status,
    [string]$Prompt,
    [string]$PromptFile,
    [string]$Model = "gpt-6.3-astra",
    [ValidateSet("low", "medium", "high", "xhigh")]
    [string]$Effort = "high",
    [ValidateSet("read-only", "workspace-write")]
    [string]$Sandbox = "read-only",
    [switch]$ReadOnly,
    [string]$WorkingDir = ""
)

$ErrorActionPreference = "Stop"
$ScriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
$RepoRoot = Split-Path -Parent $ScriptDir
if ([string]::IsNullOrWhiteSpace($WorkingDir)) {
    $WorkingDir = $RepoRoot
}
$LogDir = Join-Path $RepoRoot "logs\codex"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Find-CodexBinary {
    foreach ($name in @("codex", "codex.ps1", "codex.cmd")) {
        try {
            $cmd = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($cmd) { return $cmd.Source }
        } catch {
            # Ignore PATH entries inaccessible in restricted environments
        }
    }

    $knownPaths = @(
        "$env:APPDATA\npm\codex.ps1",
        "$env:APPDATA\npm\codex.cmd",
        "$env:LOCALAPPDATA\Programs\codex\codex.exe"
    )
    foreach ($p in $knownPaths) {
        try {
            if (Test-Path $p -ErrorAction SilentlyContinue) { return $p }
        } catch {
            # Ignore inaccessible paths
        }
    }
    return $null
}

function Get-CodexConfigSummary {
    $cfgPath = Join-Path $env:USERPROFILE ".codex\config.toml"
    if (-not (Test-Path $cfgPath -ErrorAction SilentlyContinue)) {
        return "config.toml not found"
    }
    $lines = Get-Content $cfgPath -TotalCount 20 -ErrorAction SilentlyContinue
    $m = ($lines | Where-Object { $_ -match '^\s*model\s*=' } | Select-Object -First 1)
    $e = ($lines | Where-Object { $_ -match '^\s*model_reasoning_effort\s*=' } | Select-Object -First 1)
    return "$m | $e"
}

if ($Status) {
    Write-Host "=== CODEX CLI BRIDGE STATUS ==="
    Write-Host "WorkingDir   : $WorkingDir"
    $bin = Find-CodexBinary
    if ($bin) {
        Write-Host "Binary Found : $bin"
        try {
            $ver = & $bin --version 2>&1
            Write-Host "Version      : $ver"
        } catch {
            Write-Host "Version Check: $($_.Exception.Message)"
        }
        try {
            $authOut = & $bin login status 2>&1
            Write-Host "Auth Check   : $authOut"
        } catch {
            Write-Host "Auth Check   : $($_.Exception.Message)"
        }
        Write-Host "Config       : $(Get-CodexConfigSummary)"
    } else {
        Write-Host "Binary Found : NOT FOUND (run: npm install -g @openai/codex && codex login)"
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

$bin = Find-CodexBinary
if (-not $bin) {
    Write-Error "codex CLI not found. Run with -Status for setup steps."
    exit 2
}

$effectiveSandbox = if ($ReadOnly) { "read-only" } else { $Sandbox }
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logFile = Join-Path $LogDir "codex_$stamp.log"
$lastMsgFile = Join-Path $LogDir "codex_${stamp}_last.md"

Write-Host "[DISPATCH] CLI=Codex CLI | Model=$Model (effort=$Effort) | Sandbox=$effectiveSandbox | Log=$logFile"

Push-Location $WorkingDir
try {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $prevEncoding = [Console]::InputEncoding
    $prevOutEncoding = [Console]::OutputEncoding
    $prevPsOutEncoding = $OutputEncoding
    [Console]::InputEncoding = [System.Text.Encoding]::UTF8
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
    try {
        $promptText | & $bin exec `
            -m $Model `
            -c "model_reasoning_effort=$Effort" `
            -c 'approval_policy="never"' `
            -s $effectiveSandbox `
            -C $WorkingDir `
            --ignore-user-config `
            --ephemeral `
            -o $lastMsgFile `
            - 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $logFile
        $code = $LASTEXITCODE
    } finally {
        [Console]::InputEncoding = $prevEncoding
        [Console]::OutputEncoding = $prevOutEncoding
        $OutputEncoding = $prevPsOutEncoding
        $ErrorActionPreference = $prevPref
    }

    if (Test-Path $lastMsgFile) {
        Write-Host "[LAST_MESSAGE_SAVED] $lastMsgFile"
    }
    exit $code
} finally {
    Pop-Location
}
