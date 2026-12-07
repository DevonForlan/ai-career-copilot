@echo off
rem Daily: fetch the company watchlist from public ATS APIs, re-score, back up. Run by Task Scheduler.
cd /d "%~dp0\.."
set PYTHONUTF8=1
if not exist logs mkdir logs
".venv\Scripts\python.exe" -m copilot.cli jobs fetch >> logs\daily.log 2>&1
".venv\Scripts\python.exe" -m copilot.cli db backup >> logs\daily.log 2>&1
".venv\Scripts\python.exe" -m copilot.cli publish reminders >> logs\daily.log 2>&1
