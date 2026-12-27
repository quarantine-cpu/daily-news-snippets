@echo off
title Daily News Snippets Server
echo ========================================================
echo   Launching Daily News Snippets Web Application...
echo ========================================================
echo.
python -m pip install -r requirements.txt --quiet
echo Starting FastAPI server on http://localhost:8000 ...
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
pause
