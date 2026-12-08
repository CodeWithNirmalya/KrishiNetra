@echo off
cd /d %~dp0
echo [1/4] Creating virtual environment...
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
echo [2/4] Installing packages (first time takes a few minutes)...
pip install -q -r requirements.txt uvicorn
echo [3/4] Running automated tests...
python -m pytest -q
echo [4/4] Starting API in a new window and running live demo...
start "KrishiNetra API" cmd /k ".venv\Scripts\activate && uvicorn app.main:app --port 8000"
timeout /t 10 /nobreak >nul
python demo.py
start http://127.0.0.1:8000/docs
pause
