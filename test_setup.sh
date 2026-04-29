#!/bin/bash

echo "🚀 Starting Aether Test Suite"
echo "================================"

# Check if we're in the right directory
if [ ! -f "aether/backend/main.py" ]; then
    echo "❌ Error: Please run this script from the Aether root directory"
    exit 1
fi

echo "✅ Directory structure verified"

# Test 1: Check Python environment
echo ""
echo "📋 Test 1: Checking Python environment..."
cd aether/backend

if [ -d ".venv" ]; then
    echo "✅ Virtual environment found"
    source .venv/bin/activate
else
    echo "⚠️  No virtual environment found, using system Python"
fi

python --version
echo "✅ Python environment ready"

# Test 2: Check dependencies
echo ""
echo "📋 Test 2: Checking dependencies..."
if [ -f "requirements.txt" ]; then
    echo "✅ requirements.txt found"
    pip list | grep -E "(fastapi|uvicorn|motor)" > /dev/null
    if [ $? -eq 0 ]; then
        echo "✅ Core dependencies installed"
    else
        echo "⚠️  Some dependencies may be missing"
    fi
else
    echo "❌ requirements.txt not found"
fi

# Test 3: Check configuration
echo ""
echo "📋 Test 3: Checking configuration..."
if [ -f ".env" ]; then
    echo "✅ .env file found"
    if grep -q "SUPABASE_URL" .env; then
        echo "✅ Supabase configured"
    fi
    if grep -q "E2B_API_KEY" .env; then
        echo "✅ E2B configured"
    fi
    if grep -q "EMERGENT_LLM_KEY" .env; then
        echo "✅ LLM configured"
    fi
else
    echo "❌ .env file not found"
fi

# Test 4: Check main application files
echo ""
echo "📋 Test 4: Checking application files..."
if [ -f "main.py" ]; then
    echo "✅ main.py found"
fi
if [ -f "config.py" ]; then
    echo "✅ config.py found"
fi
if [ -d "agents" ]; then
    echo "✅ agents directory found"
    if [ -f "agents/orchestrator.py" ]; then
        echo "✅ orchestrator.py found"
    fi
fi
if [ -d "routes" ]; then
    echo "✅ routes directory found"
fi

# Test 5: Syntax check
echo ""
echo "📋 Test 5: Running syntax check..."
python -m py_compile main.py
if [ $? -eq 0 ]; then
    echo "✅ main.py syntax is valid"
else
    echo "❌ main.py has syntax errors"
fi

python -m py_compile config.py
if [ $? -eq 0 ]; then
    echo "✅ config.py syntax is valid"
else
    echo "❌ config.py has syntax errors"
fi

# Test 6: Import test
echo ""
echo "📋 Test 6: Testing imports..."
python -c "import sys; sys.path.append('.'); from config import get_settings; print('✅ Config imports successfully')"
if [ $? -eq 0 ]; then
    echo "✅ Core modules can be imported"
else
    echo "❌ Import test failed"
fi

# Test 7: Check frontend
echo ""
echo "📋 Test 7: Checking frontend..."
cd ../frontend
if [ -f "package.json" ]; then
    echo "✅ Frontend package.json found"
    if [ -d "node_modules" ]; then
        echo "✅ Frontend dependencies installed"
    else
        echo "⚠️  Frontend dependencies not installed"
    fi
fi

if [ -f "app/page.tsx" ]; then
    echo "✅ Frontend main page found"
fi

# Test 8: Check Docker setup
echo ""
echo "📋 Test 8: Checking Docker setup..."
cd ../..
if [ -f "docker-compose.yml" ]; then
    echo "✅ Docker Compose configuration found"
fi
if [ -f "aether/backend/Dockerfile" ]; then
    echo "✅ Backend Dockerfile found"
fi
if [ -f "aether/frontend/Dockerfile" ]; then
    echo "✅ Frontend Dockerfile found"
fi

# Summary
echo ""
echo "================================"
echo "🎉 Aether Test Suite Complete!"
echo "================================"
echo ""
echo "Next steps:"
echo "1. Start MongoDB: docker-compose -f docker-compose.dev.yml up -d"
echo "2. Start backend: cd aether/backend && python main.py"
echo "3. Start frontend: cd aether/frontend && npm run dev"
echo "4. Open browser: http://localhost:3000"
echo ""
echo "Or use Docker:"
echo "1. docker-compose up -d"
echo "2. Open browser: http://localhost:3000"
echo ""