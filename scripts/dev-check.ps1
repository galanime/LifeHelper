param(
    [string]$ApiBase = "http://127.0.0.1:8000",
    [string]$FrontendBase = "http://127.0.0.1:5173",
    [string]$BearerToken = ""
)

$ErrorActionPreference = "Stop"
$AuthHeaders = @{}

if ($BearerToken) {
    $AuthHeaders["Authorization"] = "Bearer $BearerToken"
}

function Test-Endpoint {
    param(
        [string]$Name,
        [string]$Url,
        [switch]$Json
    )

    try {
        if ($Json) {
            $response = Invoke-RestMethod -Uri $Url -Method Get -Headers $AuthHeaders
            Write-Host "$Name ok" -ForegroundColor Green
            return $response
        }

        $response = Invoke-WebRequest -Uri $Url -Method Get -Headers $AuthHeaders -UseBasicParsing
        Write-Host "$Name ok ($($response.StatusCode))" -ForegroundColor Green
        return $response
    } catch {
        Write-Host "$Name failed: $($_.Exception.Message)" -ForegroundColor Red
        return $null
    }
}

Write-Host "Checking LifeHelper local dev services..." -ForegroundColor Cyan

$health = Test-Endpoint "Backend health" "$ApiBase/health" -Json
$runtime = Test-Endpoint "Runtime status" "$ApiBase/api/runtime" -Json
$ready = Test-Endpoint "Readiness" "$ApiBase/api/ready" -Json
$frontend = Test-Endpoint "Frontend" $FrontendBase

if ($runtime) {
    Write-Host "Queue=$($runtime.queue_mode), Search=$($runtime.search_provider), Auth=$($runtime.auth_enabled)" -ForegroundColor Yellow
}

if ($ready) {
    Write-Host "Ready=$($ready.ready)" -ForegroundColor Yellow
}

if (-not ($health -and $runtime -and $ready -and $frontend)) {
    throw "One or more local dev checks failed."
}

Write-Host "Local dev check completed." -ForegroundColor Green
