param([switch]$NoBrowser, [switch]$NoWait)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$run = Join-Path $root ".run"
New-Item -ItemType Directory -Force $run | Out-Null
$apiPort = 8102; $uiPort = 3102

function Test-Pid($file) {
  if (-not (Test-Path $file)) { return $false }
  $p = (Get-Content $file -ErrorAction SilentlyContinue | Select-Object -First 1)
  if (-not $p) { return $false }
  return [bool](Get-Process -Id ([int]$p) -ErrorAction SilentlyContinue)
}
function Test-PortBusy($port) {
  return [bool](Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
}
function Wait-Url($url, $seconds) {
  $deadline = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $deadline) {
    try { $r = Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3; if ($r.StatusCode -eq 200) { return $true } } catch { Start-Sleep -Milliseconds 700 }
  }
  return $false
}


# Start a hidden, fully detached process via WMI so it does not inherit this console's pipes
# (otherwise callers that capture output, such as the root launch scripts, would hang forever).
function Start-Detached($commandLine, $workDir) {
  $si = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
  $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $commandLine; CurrentDirectory = $workDir; ProcessStartupInformation = $si }
  if ($r.ReturnValue -ne 0) { throw "Could not start process (WMI code $($r.ReturnValue))" }
  return [int]$r.ProcessId
}

$bePid = Join-Path $run "backend.pid"; $fePid = Join-Path $run "frontend.pid"
$py = Join-Path $root ".venv\Scripts\python.exe"

if (Test-Pid $bePid) { Write-Host "Backend already running (recorded PID) - reusing." }
else {
  if (Test-PortBusy $apiPort) { Write-Host "[ERROR] Port $apiPort is in use by another program (not started by SYNAPSE). Close it or free the port."; exit 1 }
  $cmd = 'cmd.exe /c ""' + $py + '" -m uvicorn app.main:app --host 127.0.0.1 --port ' + $apiPort + ' > "' + (Join-Path $run "backend.log") + '" 2>&1"'
  $procId = Start-Detached $cmd (Join-Path $root "backend")
  Set-Content -Path $bePid -Value $procId
  Write-Host "Backend starting (PID $procId) on port $apiPort"
}
if (Test-Pid $fePid) { Write-Host "UI server already running (recorded PID) - reusing." }
else {
  if (Test-PortBusy $uiPort) { Write-Host "[ERROR] Port $uiPort is in use by another program (not started by SYNAPSE)."; exit 1 }
  $vite = Join-Path $root "frontend\node_modules\vite\bin\vite.js"
  $cmd = 'cmd.exe /c ""node" "' + $vite + '" preview --port ' + $uiPort + ' --strictPort --host 127.0.0.1 > "' + (Join-Path $run "frontend.log") + '" 2>&1"'
  $procId = Start-Detached $cmd (Join-Path $root "frontend")
  Set-Content -Path $fePid -Value $procId
  Write-Host "UI server starting (PID $procId) on port $uiPort"
}
if ($NoWait) { exit 0 }
Write-Host "Waiting for the backend (first start can take a minute)..."
if (-not (Wait-Url "http://127.0.0.1:$apiPort/api/health" 120)) { Write-Host "[ERROR] Backend did not become healthy in 120 s. See .run\backend.err.log"; exit 1 }
if (-not (Wait-Url "http://127.0.0.1:$uiPort/" 60)) { Write-Host "[ERROR] UI server did not respond in 60 s. See .run\frontend.err.log"; exit 1 }
if (-not $NoBrowser) { Start-Process "http://localhost:$uiPort" }
exit 0
