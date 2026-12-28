@echo off
cd /d "%~dp0"
echo Starting FormCoach PK...
echo Open http://127.0.0.1:8000 in Chrome or Edge.
echo Phone: use the same Wi-Fi and open http://YOUR-PC-IP:8000
start "" http://127.0.0.1:8000
python -m uvicorn app:app --host 0.0.0.0 --port 8000
pause
