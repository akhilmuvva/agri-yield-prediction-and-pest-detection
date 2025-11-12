# Helper script to start frontend (Vite) and backend (Django) in two new PowerShell windows.
# Usage: run from repository root in PowerShell (pwsh):
#   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
#   .\scripts\start-local.ps1

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendPath = Join-Path $repoRoot ''
$backendPath = Join-Path $repoRoot 'backend'

# Backend command: create venv if missing, activate, install requirements, migrate, runserver
$backendCmd = @'
Set-Location -Path "{0}"
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv
}
# Activate venv
. .\.venv\Scripts\Activate.ps1
Write-Host "Upgrading pip and installing requirements (if needed)..."
python -m pip install --upgrade pip
pip install -r requirements.txt
Write-Host "Applying migrations..."
python manage.py migrate
Write-Host "Starting Django development server on http://127.0.0.1:8000/"
python manage.py runserver
'@ -f $backendPath

# Frontend command: npm install (if node_modules missing), ensure VITE_API_BASE env, start dev server
$frontendCmd = @'
Set-Location -Path "{0}"
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing npm dependencies..."
    npm install
}
# ensure .env.local contains VITE_API_BASE
$envFile = ".env.local"
$apiLine = "VITE_API_BASE=http://127.0.0.1:8000/api"
if (-not (Test-Path $envFile) -or (Get-Content $envFile) -ne $apiLine) {
    Write-Host "Writing $envFile with VITE_API_BASE"
    Set-Content -Path $envFile -Value $apiLine -Encoding UTF8
}
Write-Host "Starting Vite dev server (will print the exact URL)..."
npm run dev
'@ -f $frontendPath

# Start backend in a new PowerShell window
Start-Process -FilePath "pwsh" -ArgumentList @('-NoExit','-Command', $backendCmd) -WindowStyle Normal
Start-Sleep -Milliseconds 500
# Start frontend in a new PowerShell window
Start-Process -FilePath "pwsh" -ArgumentList @('-NoExit','-Command', $frontendCmd) -WindowStyle Normal

Write-Host "Started backend and frontend in new windows. Waiting for services to become healthy..."

# --- wait/poll for backend and frontend to respond, then open the browser
$backendHealth = 'http://127.0.0.1:8000/api/yield/model_info/'
$frontendBase = 'http://127.0.0.1:5173/'
$maxWaitSec = 180
$intervalSec = 2
$start = Get-Date
$backendReady = $false
$frontendReady = $false

Write-Host "Waiting up to $maxWaitSec seconds for backend ($backendHealth) and frontend ($frontendBase) to respond..."
while ((New-TimeSpan -Start $start).TotalSeconds -lt $maxWaitSec) {
    if (-not $backendReady) {
        try {
            $resp = Invoke-WebRequest -Uri $backendHealth -Method GET -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
            if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 300) {
                $backendReady = $true
                Write-Host "Backend responded OK"
            }
        } catch {
            # still starting
        }
    }

    if (-not $frontendReady) {
        try {
            $f = Invoke-WebRequest -Uri $frontendBase -Method GET -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
            if ($f.StatusCode -ge 200 -and $f.StatusCode -lt 500) {
                # Vite may return 200 or redirect; consider it ready if we get any response
                $frontendReady = $true
                Write-Host "Frontend responded (Vite likely ready)"
            }
        } catch {
            # still starting
        }
    }

    if ($backendReady -and $frontendReady) { break }
    Start-Sleep -Seconds $intervalSec
}

if ($backendReady -and $frontendReady) {
    Write-Host "Both services are up. Opening frontend in the default browser: $frontendBase"
    try {
        Start-Process $frontendBase
    } catch {
        Write-Host "Could not open the browser automatically. Please open $frontendBase manually."
    }
} else {
    Write-Host "Timed out waiting for services. Backend ready: $backendReady; Frontend ready: $frontendReady"
    Write-Host "You can check the logs in the two opened PowerShell windows. Backend API base: http://127.0.0.1:8000/api/"
}