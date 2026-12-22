param(
    [Parameter(Mandatory = $true)]
    [string]$BaseUrl,
    [string]$VercelOrigin = "https://cashcompass-v3-1.vercel.app"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$Base = $BaseUrl.Trim().TrimEnd("/")
if (-not ($Base -match "^https?://")) {
    throw "BaseUrl must start with http:// or https:// (got: $BaseUrl)"
}

Write-Host "=== CashCompass Live Deploy Verification ==="
Write-Host "Target API   : $Base"
Write-Host "Vercel Origin: $VercelOrigin"

# 1. Wake-up & Health Check (handles Render Free Tier cold start)
$health = $null
$maxAttempts = 12
for ($i = 1; $i -le $maxAttempts; $i++) {
    try {
        $health = Invoke-RestMethod -Uri "$Base/api/v1/health" -Method Get -TimeoutSec 15
        if ($health -and $health.status -eq "ok") {
            break
        }
    } catch {
        Write-Host "[Attempt $i/$maxAttempts] Waiting for backend wake-up..."
        if ($i -lt $maxAttempts) {
            Start-Sleep -Seconds 5
        }
    }
}
if (-not $health -or $health.status -ne "ok") {
    throw "Health check failed after $maxAttempts attempts: $Base/api/v1/health"
}
Write-Host "[OK] 1. HEALTH: version=$($health.version) mode=$($health.contract_mode) sqlite=$($health.sqlite_available)"

# 2. CORS Preflight Check
$corsResp = Invoke-WebRequest -Uri "$Base/api/v1/cases" -Method Options -Headers @{
    Origin                         = $VercelOrigin
    "Access-Control-Request-Method" = "GET"
} -TimeoutSec 15 -UseBasicParsing
$acao = $corsResp.Headers["Access-Control-Allow-Origin"]
if ($acao -ne $VercelOrigin) {
    throw "CORS mismatch: expected '$VercelOrigin', got '$acao'"
}
Write-Host "[OK] 2. CORS  : HTTP $($corsResp.StatusCode) ACAO=$acao"

# 3. Demo Cases Check
$cases = Invoke-RestMethod -Uri "$Base/api/v1/cases?only_demo=true&role=rm" -Method Get -TimeoutSec 15
$caseIds = @($cases.cases | ForEach-Object { $_.sme_id })
if ($cases.total -ne 4) {
    throw "Expected 4 demo cases, got $($cases.total): $($caseIds -join ',')"
}
Write-Host "[OK] 3. CASES : total=$($cases.total) ids=$($caseIds -join ',')"

# 4. What-If Check (SME1338 bill extension)
$wiBody = @{
    bill_id                 = "AP-SME1338-0037"
    supplier_extension_days = 15
} | ConvertTo-Json
$wi = Invoke-RestMethod -Uri "$Base/api/v1/cases/SME1338/what-if?role=rm" `
    -Method Post `
    -ContentType "application/json; charset=utf-8" `
    -Body ([System.Text.Encoding]::UTF8.GetBytes($wiBody)) `
    -TimeoutSec 20
if ($wi.base_need_vnd -ne 368000000 -or $wi.adjusted_need_vnd -ne 352000000 -or $wi.adjusted_need_date -ne "2026-12-20") {
    throw "Unexpected What-If result: $($wi | ConvertTo-Json -Compress)"
}
Write-Host "[OK] 4. WHATIF: SME1338 $($wi.base_need_vnd) -> $($wi.adjusted_need_vnd) need_date=$($wi.adjusted_need_date)"

# 5. Live AI Chat Check (UTF-8 Vietnamese)
$chatBody = @{
    role    = "rm"
    persona = "credit_reviewer"
    message = "Tóm tắt nhu cầu vốn và bước tiếp theo?"
} | ConvertTo-Json
$chat = Invoke-RestMethod -Uri "$Base/api/v1/cases/SME1338/chat" `
    -Method Post `
    -ContentType "application/json; charset=utf-8" `
    -Body ([System.Text.Encoding]::UTF8.GetBytes($chatBody)) `
    -TimeoutSec 40
$g = $chat.guardrails
$tools = @($chat.used_tools) -join ","
Write-Host "[OK] 5. CHAT  : provider=$($g.provider_used) verified=$($g.numbers_verified) pii_masked=$($g.pii_masked) tools=$tools"
if ($g.provider_used -eq "deterministic_fallback") {
    Write-Warning "CHAT fell back to deterministic_fallback. Check GEMINI_API_KEY / OPENAI_API_KEY and model settings on Render."
}

Write-Host ""
Write-Host "LIVE DEPLOY VERIFIED"
