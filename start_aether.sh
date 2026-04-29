#!/bin/bash

echo "============================================================"
echo "AETHER - AI POWERED APP BUILDER"
echo "============================================================"
echo ""
echo "Starting Aether development environment..."
echo ""

# Check if we're in the right directory
if [ ! -f "aether/backend/main.py" ]; then
    echo "Error: Please run this script from the Aether root directory"
    exit 1
fi

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "Checking prerequisites..."

if ! command_exists python3; then
    echo "Error: Python 3 is required but not installed"
    exit 1
fi

if ! command_exists node; then
    echo "Error: Node.js is required but not installed"
    exit 1
fi

if ! command_exists npm; then
    echo "Error: npm is required but not installed"
    exit 1
fi

echo "✓ All prerequisites found"
echo ""

# Check if MongoDB is needed
if ! command_exists mongod && ! command_exists docker; then
    echo "Warning: MongoDB or Docker not found"
    echo "You may need to start MongoDB separately"
    echo ""
fi

# Start backend
echo "Starting backend server..."
cd aether/backend

# Check if virtual environment exists
if [ -d ".venv" ]; then
    echo "✓ Virtual environment found"
    source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate
else
    echo "Creating virtual environment..."
    python3 -m venv .venv
    source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate
    pip install -r requirements.txt
fi

# Start backend in background
echo "Starting FastAPI server on http://localhost:8000"
python main.py &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Check if backend started successfully
if curl -s http://localhost:8000/api/health > /dev/null; then
    echo "✓ Backend started successfully"
else
    echo "Warning: Backend may not have started properly"
fi

cd ../..

# Start frontend
echo ""
echo "Starting frontend server..."
cd aether/frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi

# Start frontend in background
echo "Starting Next.js server on http://localhost:3000"
npm run dev &
FRONTEND_PID=$!

# Wait for frontend to start
sleep 5

cd ../..

echo ""
echo "============================================================"
echo "AETHER IS READY!"
echo "============================================================"
echo ""
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "API Docs: http://localhost:8000/api/docs"
echo ""
echo "To build your first app:"
echo "1. Open http://localhost:3000 in your browser"
echo "2. Click 'New project'"
echo "3. Enter a description like: 'Create a todo list app'"
echo "4. Click 'Build' and watch the magic happen!"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Stopping Aether..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "Aether stopped. Goodbye!"
    exit 0
}

# Set trap for cleanup
trap cleanup SIGINT SIGTERM

# Keep script running
wait