@echo off
echo.
echo  ========================================
echo    StyleGAN2 Anime Generator  v2.0
echo  ========================================
echo.
echo  Starting FastAPI server on http://localhost:8000
echo  Open your browser at: http://localhost:8000
echo.
echo  Press Ctrl+C to stop the server.
echo.

cd /d "%~dp0"
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

pause
