@echo off
cd /d "%~dp0"
echo Starting EDMO Campaign Planner...
echo Open http://127.0.0.1:8000 if your browser does not open.
start "" /b cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000"
python -m app.server
pause
