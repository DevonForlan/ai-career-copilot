@echo off
rem AI Career Copilot - one-click start (Windows). Double-click this file.
rem Creates .venv on first run, installs requirements when they change, starts the dashboard on
rem http://127.0.0.1:8000 (this PC only) and opens your browser. Close this window to stop.
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set PORT=8000

if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Creating Python virtual environment...
  where py >nul 2>nul
  if not errorlevel 1 ( py -3 -m venv .venv ) else ( python -m venv .venv )
  if not exist ".venv\Scripts\python.exe" goto :nopython
)

set STAMP=.venv\requirements.sha256
set REQHASH=
for /f "skip=1 tokens=* delims=" %%h in ('certutil -hashfile requirements.txt SHA256') do if not defined REQHASH set REQHASH=%%h
set OLDHASH=
if exist "%STAMP%" set /p OLDHASH=<"%STAMP%"
if not "%REQHASH%"=="%OLDHASH%" (
  echo [2/3] Installing / updating dependencies...
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
  if errorlevel 1 goto :piperr
  > "%STAMP%" echo %REQHASH%
)

powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:%PORT%/healthz -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if not errorlevel 1 (
  echo Already running - opening browser.
  start "" http://127.0.0.1:%PORT%/
  exit /b 0
)

echo [3/3] Starting AI Career Copilot on http://127.0.0.1:%PORT%/  (close this window to stop)
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:%PORT%/'"
".venv\Scripts\python.exe" -m copilot.cli serve --port %PORT%
exit /b %errorlevel%

:nopython
echo Python 3.11+ was not found. Install it from https://www.python.org/downloads/windows/ (tick "Add to PATH"), then run start.bat again.
pause
exit /b 1

:piperr
echo Dependency installation failed - see the messages above (network / proxy?).
pause
exit /b 1
