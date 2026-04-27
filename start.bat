@echo off
chcp 65001 >nul 2>&1
title Spatial Situation Demo

echo.
echo  ╔══════════════════════════════════════╗
echo  ║   SPATIAL SITUATION DEMO             ║
echo  ║   Starting services...               ║
echo  ╚══════════════════════════════════════╝
echo.

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERROR] Python is not installed.
    echo  Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

:: Install dependencies (skip if already installed)
cd /d "%~dp0backend"
echo  [1/4] Checking dependencies...
pip show fastapi >nul 2>&1
if %errorlevel% neq 0 (
    echo  [1/4] Installing dependencies (first time only)...
    pip install -r requirements.txt -q
) else (
    echo  [1/4] Dependencies OK
)

:: Check .env
if not exist ".env" (
    echo.
    echo  [ERROR] backend\.env file not found!
    echo  Please copy .env.example to .env and fill in your API keys.
    echo.
    pause
    exit /b 1
)

:: Kill old processes on ports 8000 and 5500
echo  [2/4] Cleaning up old processes...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000" ^| findstr "LISTENING" 2^>nul') do (
    taskkill /f /pid %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5500" ^| findstr "LISTENING" 2^>nul') do (
    taskkill /f /pid %%a >nul 2>&1
)

:: Start backend
echo  [3/4] Starting backend (port 8000)...
cd /d "%~dp0backend"
start /min "SSD-Backend" cmd /c "python -m uvicorn app:app --port 8000 2>&1"

:: Start frontend
echo  [4/4] Starting frontend (port 5500)...
cd /d "%~dp0frontend"
start /min "SSD-Frontend" cmd /c "python -m http.server 5500 2>&1"

:: Wait for backend to be ready
echo.
echo  Waiting for services to start...
timeout /t 4 >nul

:: Open browser
start http://127.0.0.1:5500

echo.
echo  ╔══════════════════════════════════════╗
echo  ║   READY                              ║
echo  ║                                      ║
echo  ║   Map:   http://localhost:5500       ║
echo  ║   Agent: http://localhost:5500/agent/║
echo  ║   API:   http://localhost:8000       ║
echo  ║                                      ║
echo  ║   Close this window to stop all.     ║
echo  ╚══════════════════════════════════════╝
echo.
pause
:: When user closes, kill the services
taskkill /fi "windowtitle eq SSD-Backend*" /f >nul 2>&1
taskkill /fi "windowtitle eq SSD-Frontend*" /f >nul 2>&1
