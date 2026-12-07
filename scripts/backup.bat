@echo off
rem Online backup of data\copilot.db into data\backups\ (keeps the newest 30).
cd /d "%~dp0\.."
set PYTHONUTF8=1
".venv\Scripts\python.exe" -m copilot.cli db backup
