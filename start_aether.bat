@echo off
REM Aether Startup Script for Windows

echo ============================================================
echo AETHER - AI POWERED APP BUILDER
echo ============================================================
echo.
echo Starting Aether development environment...
echo.

REM Check if we're in the right directory
if not exist "aether\backend\main.py" (
    echo Error: Please run this script from the Aether root directory
    pause
    exit /b 1
)

REM Check prerequisites
echo Checking prerequisites...

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is required but not installed
    pause
    exit /b 1
)

where node >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Node.js is required but not installed
    pause
    exit /b 1
)

where npm >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: npm is required but not installed
    pause
    exit /b 1
)

echo [OK] All prerequisites found
echo.

REM Start backend
echo Starting backend server...
cd aether\backend

REM Check if virtual environment exists
if exist ".venv" (
    echo [OK] Virtual environment found
    call .venv\Scripts\activate.bat
) else (
    echo Creating virtual environment...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    pip install -r requirements.txt
)

REM Start backend in new window
echo Starting FastAPI server on http://localhost:8000
start "Aether Backend" cmd /k ".venv\Scripts\activate.bat && python main.py"

REM Wait for backend to start
timeout /t 3 /nobreak >nul

cd ..\..

REM Start frontend
echo.
echo Starting frontend server...
cd aether\frontend

REM Check if node_modules exists
if not exist "node_modules" (
    echo Installing frontend dependencies...
    call npm install
)

REM Start frontend in new window
echo Starting Next.js server on http://localhost:3000
start "Aether Frontend" cmd /k "npm run dev"

REM Wait for frontend to start
timeout /t 5 /nobreak >nul

cd ..\..

echo.
echo ============================================================
echo AETHER IS READY!
echo ============================================================
echo.
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:8000/api/docs
echo.
echo To build your first app:
echo 1. Open http://localhost:3000 in your browser
echo 2. Click 'New project'
echo 3. Enter a description like: 'Create a todo list app'
echo 4. Click 'Build' and watch the magic happen!
echo.
echo Press any key to close this window (servers will continue running)
pause >nul