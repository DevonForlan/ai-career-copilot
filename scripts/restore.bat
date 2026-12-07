@echo off
rem Usage: scripts\restore.bat data\backups\copilot-YYYYMMDD-HHMMSS.db   (stop the app first)
cd /d "%~dp0\.."
set PYTHONUTF8=1
if "%~1"=="" ( echo usage: scripts\restore.bat ^<backup-file^> & exit /b 2 )
".venv\Scripts\python.exe" -m copilot.cli db restore "%~1"
