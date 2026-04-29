#!/bin/bash

echo "============================================================"
echo "AETHER PRODUCTION STARTUP"
echo "============================================================"
echo ""

# Kill any existing processes
echo "Cleaning up existing processes..."
pkill -f "uvicorn" 2>/dev/null || true
pkill -f "next dev" 2>/dev/null || true
sleep 2

# Set environment variables
export ENVIRONMENT=production
export TEST_MODE=true

echo "Starting Aether in production mode..."
echo ""

# Start backend
echo "[1/2] Starting backend server..."
cd aether/backend

# Create logs directory
mkdir -p logs

# Start backend with production settings
nohup python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1 > logs/backend.log 2>&1 &
BACKEND_PID=$!

echo "Backend PID: $BACKEND_PID"
echo "Backend logs: aether/backend/logs/backend.log"

# Wait for backend to start
echo "Waiting for backend to start..."
sleep 5

# Check if backend is running
if curl -s http://localhost:8000/api/health > /dev/null; then
    echo "✓ Backend started successfully"
else
    echo "✗ Backend failed to start"
    echo "Check logs: aether/backend/logs/backend.log"
    exit 1
fi

cd ../..

# Start frontend
echo ""
echo "[2/2] Starting frontend server..."
cd aether/frontend

# Start frontend
nohup npm run dev > logs/frontend.log 2>&1 &
FRONTEND_PID=$!

echo "Frontend PID: $FRONTEND_PID"
echo "Frontend logs: aether/frontend/logs/frontend.log"

# Wait for frontend to start
echo "Waiting for frontend to start..."
sleep 8

# Check if frontend is running
if curl -s http://localhost:3000 > /dev/null; then
    echo "✓ Frontend started successfully"
else
    echo "✗ Frontend failed to start"
    echo "Check logs: aether/frontend/logs/frontend.log"
    exit 1
fi

cd ../..

echo ""
echo "============================================================"
echo "AETHER IS RUNNING IN PRODUCTION MODE!"
echo "============================================================"
echo ""
echo "Access URLs:"
echo "  Frontend: http://localhost:3000"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/api/docs"
echo ""
echo "Process IDs:"
echo "  Backend:  $BACKEND_PID"
echo "  Frontend: $FRONTEND_PID"
echo ""
echo "Logs:"
echo "  Backend:  aether/backend/logs/backend.log"
echo "  Frontend: aether/frontend/logs/frontend.log"
echo ""
echo "To stop Aether:"
echo "  kill $BACKEND_PID $FRONTEND_PID"
echo ""
echo "To view logs:"
echo "  tail -f aether/backend/logs/backend.log"
echo "  tail -f aether/frontend/logs/frontend.log"
echo ""
echo "============================================================"
echo "AETHER READY FOR TESTING!"
echo "============================================================"
echo ""
echo "Open http://localhost:3000 in your browser to start using Aether"
echo ""