$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonExe = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw 'Environment not found. Create it with: python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt'
}
$env:MARKETMIND_API_URL = 'http://127.0.0.1:8002'
$healthUrl = 'http://127.0.0.1:8002/health'
function Test-MarketMindApi {
    try {
        $health = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2
        return $health.service -eq 'MarketMind AI API'
    } catch {
        return $false
    }
}
# Refresh this project's existing FastAPI process so code changes are loaded.
$projectPythonPath = [System.IO.Path]::GetFullPath($pythonExe)
$oldApiProcesses = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" -ErrorAction SilentlyContinue | Where-Object {
    $_.ExecutablePath -and
    $_.ExecutablePath.Equals($projectPythonPath, [System.StringComparison]::OrdinalIgnoreCase) -and
    $_.CommandLine -match 'uvicorn\s+api:app' -and
    $_.CommandLine -match '--port\s+8002'
}
foreach ($oldApi in $oldApiProcesses) {
    Stop-Process -Id $oldApi.ProcessId -Force -ErrorAction SilentlyContinue
}
$apiReady = Test-MarketMindApi
if (-not $apiReady) {
    Start-Process -FilePath $pythonExe -ArgumentList @('-m','uvicorn','api:app','--host','127.0.0.1','--port','8002') -WorkingDirectory $projectRoot -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 20 -and -not $apiReady; $attempt++) {
        Start-Sleep -Milliseconds 500
        $apiReady = Test-MarketMindApi
    }
}
if (-not $apiReady) { throw 'FastAPI ne démarre pas sur le port 8002. Fermez le terminal de l’ancienne application, puis relancez ce script.' }
& $pythonExe -m streamlit run (Join-Path $projectRoot 'app.py') --server.port 8501
