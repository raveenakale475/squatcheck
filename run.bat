@echo off
cd /d %~dp0
where ffmpeg >nul 2>nul || (echo Install ffmpeg first: winget install ffmpeg & exit /b 1)
if not exist .venv py -3.12 -m venv .venv
.venv\Scripts\pip install -q -r requirements.txt
echo Open http://127.0.0.1:8000
.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000
