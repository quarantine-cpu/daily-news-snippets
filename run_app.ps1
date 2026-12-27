Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "   Daily News Snippets - Fast Web Application" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Starting Web Server at http://localhost:8000 ..." -ForegroundColor Yellow
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
