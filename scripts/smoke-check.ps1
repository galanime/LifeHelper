param(
    [string]$ApiBase = "http://127.0.0.1:8000",
    [string]$FrontendBase = "http://127.0.0.1:5173",
    [string]$BearerToken = "",
    [string]$SessionId = "smoke-session",
    [string]$Message = "Please summarize this smoke test run and confirm the async pipeline works."
)

$ErrorActionPreference = "Stop"
$AuthHeaders = @{}

if ($BearerToken) {
    $AuthHeaders["Authorization"] = "Bearer $BearerToken"
}

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-JsonSummary {
    param(
        [string]$Label,
        [object]$Value
    )

    $json = $Value | ConvertTo-Json -Depth 8 -Compress
    if ($json.Length -gt 500) {
        $json = $json.Substring(0, 500) + "..."
    }
    Write-Host "${Label}: $json" -ForegroundColor DarkGray
}

function Invoke-JsonGet {
    param([string]$Url)
    try {
        return Invoke-RestMethod -Uri $Url -Method Get -Headers $AuthHeaders
    } catch {
        throw "GET $Url failed: $($_.Exception.Message)"
    }
}

function Invoke-JsonPost {
    param(
        [string]$Url,
        [hashtable]$Body
    )

    try {
        return Invoke-RestMethod -Uri $Url -Method Post -Headers $AuthHeaders -ContentType "application/json" -Body ($Body | ConvertTo-Json)
    } catch {
        throw "POST $Url failed: $($_.Exception.Message)"
    }
}

Write-Step "Checking backend health"
$health = Invoke-JsonGet "$ApiBase/health"
Write-Host "Backend health: $($health.status)" -ForegroundColor Green

Write-Step "Checking runtime status"
$runtime = Invoke-JsonGet "$ApiBase/api/runtime"
Write-Host "LLM: $($runtime.llm_provider) | ready=$($runtime.llm_ready)" -ForegroundColor Yellow
Write-Host "Search: $($runtime.search_provider) | ready=$($runtime.search_ready)" -ForegroundColor Yellow
Write-Host "Session: $($runtime.session_backend) | ready=$($runtime.session_ready)" -ForegroundColor Yellow
Write-Host "Queue: $($runtime.queue_mode)" -ForegroundColor Yellow
Write-Host "Auth enabled: $($runtime.auth_enabled)" -ForegroundColor Yellow

if ($runtime.auth_enabled -and -not $BearerToken) {
    throw "Runtime reports auth is enabled. Re-run smoke-check with -BearerToken <token>."
}

Write-Step "Checking readiness"
$ready = Invoke-JsonGet "$ApiBase/api/ready"
Write-Host "Ready: $($ready.ready)" -ForegroundColor Yellow
foreach ($readinessMessage in $ready.messages) {
    Write-Host "- $readinessMessage" -ForegroundColor DarkYellow
}
if (-not $ready.ready) {
    Write-JsonSummary "Readiness checks" $ready.checks
    throw "Readiness check failed. Fix missing configuration before running the full smoke test."
}

Write-Step "Checking tool catalog"
$tools = Invoke-JsonGet "$ApiBase/api/tools"
Write-Host "Tool count: $($tools.tools.Count)" -ForegroundColor Green

Write-Step "Submitting async chat smoke test"
$submit = Invoke-JsonPost "$ApiBase/api/chat/async" @{
    session_id = $SessionId
    message    = $Message
}
Write-Host "Task submitted: $($submit.task_id) | mode=$($submit.mode) | status=$($submit.status)" -ForegroundColor Yellow

$attempt = 0
$maxAttempts = 10
$taskStatus = $null

do {
    Start-Sleep -Milliseconds 800
    $taskStatus = Invoke-JsonGet "$ApiBase/api/tasks/$($submit.task_id)"
    $attempt += 1
    Write-Host "Task poll $attempt/$maxAttempts => $($taskStatus.status)" -ForegroundColor Yellow
} while ($taskStatus.status -in @("pending", "running") -and $attempt -lt $maxAttempts)

if ($taskStatus.status -ne "completed") {
    Write-JsonSummary "Final task payload" $taskStatus
    throw "Async smoke test did not complete successfully. Final status: $($taskStatus.status)"
}

Write-Host "Async smoke test completed." -ForegroundColor Green
Write-JsonSummary "Task result" $taskStatus.result

Write-Step "Checking session replay"
$replay = Invoke-JsonGet "$ApiBase/api/sessions/$SessionId/replay"
Write-Host "Replay available: $($replay.available) | events=$($replay.events.Count)" -ForegroundColor Yellow
if (-not $replay.available -or $replay.events.Count -eq 0) {
    Write-JsonSummary "Replay payload" $replay
    throw "Session replay was not available after the completed async run."
}

Write-Step "Checking manual tool runner"
$toolRun = Invoke-JsonPost "$ApiBase/api/tools/run" @{
    tool_name = "note_generator"
    action    = "run"
    params    = @{
        content = "Summarize this smoke test tool run."
    }
}
Write-Host "Tool run: $($toolRun.tool_name) | status=$($toolRun.status)" -ForegroundColor Yellow
if ($toolRun.status -ne "done" -or -not $toolRun.output) {
    Write-JsonSummary "Tool run payload" $toolRun
    throw "Manual tool runner smoke test failed."
}

Write-Step "Checking frontend"
try {
    $frontend = Invoke-WebRequest -Uri $FrontendBase -Method Get -UseBasicParsing
} catch {
    throw "Frontend check failed at $FrontendBase`: $($_.Exception.Message)"
}
Write-Host "Frontend status: $($frontend.StatusCode)" -ForegroundColor Green

Write-Host ""
Write-Host "Smoke check completed." -ForegroundColor Green
