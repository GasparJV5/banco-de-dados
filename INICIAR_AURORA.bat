@echo off
cd /d "%~dp0"
start "" "http://127.0.0.1:5080"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" start_server.py
) else (
    python start_server.py
)
pause
