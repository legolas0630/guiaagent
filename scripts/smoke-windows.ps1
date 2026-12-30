param(
    [string]$Bin = "dist-exe\guiaagent\guiaagent.exe",
    [int]$Port = 8791
)

$ErrorActionPreference = "Stop"

$Tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("guiaagent-smoke-" + [System.Guid]::NewGuid().ToString("N"))
$HomeDir = Join-Path $Tmp "home"
$StdoutLog = Join-Path $Tmp "stdout.log"
$StderrLog = Join-Path $Tmp "stderr.log"
New-Item -ItemType Directory -Path $HomeDir -Force | Out-Null

$PreviousHome = $env:GUIAAGENT_HOME
$Process = $null

try {
    $env:GUIAAGENT_HOME = $HomeDir
    $Process = Start-Process -FilePath $Bin `
        -ArgumentList @("serve", "--profile", "agents", "--no-browser", "--port", "$Port") `
        -RedirectStandardOutput $StdoutLog `
        -RedirectStandardError $StderrLog `
        -PassThru -NoNewWindow

    $BaseUrl = "http://127.0.0.1:$Port"
    $Healthy = $false
    for ($i = 0; $i -lt 50; $i++) {
        try {
            $Health = Invoke-RestMethod -Uri "$BaseUrl/api/health" -TimeoutSec 2
            if ($Health.status -eq "ok") {
                $Healthy = $true
                break
            }
        } catch {
            if ($Process.HasExited) { break }
            Start-Sleep -Milliseconds 200
        }
    }
    if (-not $Healthy) {
        throw "GuiaAgent did not become healthy on $BaseUrl."
    }

    $Bootstrap = Invoke-RestMethod -Uri "$BaseUrl/api/bootstrap" -TimeoutSec 5
    if ($Bootstrap.profile -ne "agents") {
        throw "Expected profile 'agents', got '$($Bootstrap.profile)'."
    }

    $AgentsResp = Invoke-WebRequest -Uri "$BaseUrl/api/agents" -UseBasicParsing -TimeoutSec 5
    if ($AgentsResp.StatusCode -ne 200) {
        throw "Expected /api/agents HTTP 200, got $($AgentsResp.StatusCode)."
    }

    $McpStatus = 0
    try {
        $McpResp = Invoke-WebRequest -Uri "$BaseUrl/api/mcp/servers" -UseBasicParsing -TimeoutSec 5
        $McpStatus = [int]$McpResp.StatusCode
    } catch {
        if ($_.Exception.Response) {
            $McpStatus = [int]$_.Exception.Response.StatusCode
        } else {
            throw
        }
    }
    if ($McpStatus -ne 403) {
        throw "Expected /api/mcp/servers HTTP 403 in agents profile, got $McpStatus."
    }

    $Payload = '{"input_text":"Necesito una landing page para mi estudio."}'
    $Session = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/sessions" `
        -ContentType "application/json" -Body $Payload -TimeoutSec 10
    if ($Session.status -ne "ready") {
        throw "Expected session status 'ready', got '$($Session.status)'."
    }
    if (-not $Session.draft -or -not $Session.draft.body) {
        throw "Session response had no draft body."
    }

    Write-Host "Windows smoke OK: agents profile, MCP blocked, session/draft ready"
} finally {
    if ($Process -and -not $Process.HasExited) {
        Stop-Process -Id $Process.Id -Force -ErrorAction SilentlyContinue
        $Process.WaitForExit(5000) | Out-Null
    }
    if ($null -eq $PreviousHome) {
        Remove-Item Env:GUIAAGENT_HOME -ErrorAction SilentlyContinue
    } else {
        $env:GUIAAGENT_HOME = $PreviousHome
    }
    Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue
}
