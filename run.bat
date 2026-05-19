@echo off
cd /d "%~dp0"
set PROJ=%~dp0

echo -----------------------------------------------
echo  Meeting Intelligence System — Starting...
echo -----------------------------------------------
echo.

:: Kill port 8000
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    echo Freeing port 8000 PID %%a
    taskkill /PID %%a /F >nul 2>&1
)

:: Kill port 8501
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr ":8501 " ^| findstr "LISTENING"') do (
    echo Freeing port 8501 PID %%a
    taskkill /PID %%a /F >nul 2>&1
)

timeout /t 2 /nobreak >nul

:: Start API in new window
start "API - port 8000" cmd /k "cd /d %PROJ% && python -m uvicorn api.main:app --host 127.0.0.1 --port 8000"

echo Waiting for API to start...
timeout /t 5 /nobreak >nul

:: Start UI in new window
start "UI - port 8501" cmd /k "cd /d %PROJ% && python -m streamlit run frontend/app.py --server.port 8501"

echo Waiting for UI to start...
timeout /t 5 /nobreak >nul

:: Open browser
start http://localhost:8501

echo.
echo -----------------------------------------------
echo  DONE. Two windows opened:
echo    - "API - port 8000"  (keep it open)
echo    - "UI  - port 8501"  (keep it open)
echo  Browser opened at http://localhost:8501
echo  Close this window. It is safe to do so.
echo -----------------------------------------------
pause
