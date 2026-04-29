@echo off
REM Aether Production Startup Script for Windows

echo ============================================================
echo AETHER PRODUCTION STARTUP
echo ============================================================
echo.

REM Set environment variables
set ENVIRONMENT=production
set TEST_MODE=true

echo Cleaning up existing processes...
taskkill /F /IM python.exe 2>NUL
taskkill /F /IM node.exe 2>NUL
timeout /t 2 /nobreak >NUL

echo Starting Aether in production mode...
echo.

REM Start backend
echo [1/2] Starting backend server...
cd aether\backend

REM Create logs directory
if not exist logs mkdir logs

REM Start backend
start "Aether Backend" cmd /k "python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1"

echo Backend starting...
timeout /t 5 /nobreak >NUL

REM Check if backend is running
curl -s http://localhost:8000/api/health >NUL
if %errorlevel% equ 0 (
    echo [OK] Backend started successfully
) else (
    echo [ERROR] Backend failed to start
    pause
    exit /b 1
)

cd ..\..

REM Start frontend
echo.
echo [2/2] Starting frontend server...
cd aether\frontend

REM Start frontend
start "Aether Frontend" cmd /k "npm run start"

echo Frontend starting...
timeout /t 8 /nobreak >NUL

REM Check if frontend is running
curl -s http://localhost:3000 >NUL
if %errorlevel% equ 0 (
    echo [OK] Frontend started successfully
) else (
    echo [ERROR] Frontend failed to start
    pause
    exit /b 1
)

cd ..\..

echo.
echo ============================================================
echo AETHER IS RUNNING IN PRODUCTION MODE!
echo ============================================================
echo.
echo Access URLs:
echo   Frontend: http://localhost:3000
echo   Backend:  http://localhost:8000
echo   API Docs: http://localhost:8000/api/docs
echo.
echo ============================================================
echo AETHER READY FOR TESTING!
echo ============================================================
echo.
echo Open http://localhost:3000 in your browser to start using Aether
echo.
echo Press any key to close this window (servers will continue running)
pause >NUL