@echo off
REM Start Slimme Sourcing op Windows. Dubbelklik dit bestand.
cd /d "%~dp0"
set NEXT_TELEMETRY_DISABLED=1

where python >nul 2>nul || (echo Python niet gevonden. Installeer Python 3.10 of nieuwer. & pause & exit /b 1)
where npm >nul 2>nul || (echo Node.js niet gevonden. Installeer Node.js 20 of nieuwer. & pause & exit /b 1)

if not exist "backend\.venv" (
  echo Python-omgeving maken...
  python -m venv backend\.venv
)
echo Python-pakketten installeren...
backend\.venv\Scripts\python -m pip install -q -r backend\requirements.txt

if not exist "frontend\node_modules" (
  echo Node-pakketten installeren...
  pushd frontend
  call npm install --no-fund --no-audit
  popd
)

start "Slimme Sourcing - backend" cmd /k "backend\.venv\Scripts\python backend\run.py"
start "Slimme Sourcing - frontend" cmd /k "cd frontend && set NEXT_TELEMETRY_DISABLED=1 && npm run dev"
echo Even wachten tot alles draait...
timeout /t 8 >nul
start "" http://localhost:3000
