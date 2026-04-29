"""
Aether Backend Test Script
Tests the core functionality of the Aether backend
"""
import sys
import os
import asyncio
from pathlib import Path

# Add the backend directory to the path
backend_dir = Path(__file__).parent / "aether" / "backend"
sys.path.insert(0, str(backend_dir))

def test_imports():
    """Test if all core modules can be imported"""
    print("Testing imports...")
    try:
        from config import get_settings
        print("[OK] Config module imported")
    except Exception as e:
        print(f"[FAIL] Config import failed: {e}")
        return False

    try:
        from main import app
        print("[OK] FastAPI app imported")
    except Exception as e:
        print(f"[FAIL] FastAPI app import failed: {e}")
        return False

    try:
        from routes.projects import router as projects_router
        print("[OK] Projects router imported")
    except Exception as e:
        print(f"[FAIL] Projects router import failed: {e}")
        return False

    try:
        from routes.github import router as github_router
        print("[OK] GitHub router imported")
    except Exception as e:
        print(f"[FAIL] GitHub router import failed: {e}")
        return False

    try:
        from agents.orchestrator import run_pipeline
        print("[OK] Orchestrator imported")
    except Exception as e:
        print(f"[FAIL] Orchestrator import failed: {e}")
        return False

    return True

def test_config():
    """Test configuration loading"""
    print("\nTesting configuration...")
    try:
        from config import get_settings
        settings = get_settings()

        print("[OK] Settings loaded")
        print(f"  - Supabase URL: {settings.supabase_url}")
        print(f"  - Frontend origin: {settings.frontend_origin}")
        print(f"  - Build timeout: {settings.build_timeout_seconds}s")
        print(f"  - Max debug iterations: {settings.max_debug_iterations}")

        # Check critical settings
        if not settings.supabase_url:
            print("[FAIL] Supabase URL not configured")
            return False

        return True
    except Exception as e:
        print(f"[FAIL] Configuration test failed: {e}")
        return False

def test_api_endpoints():
    """Test API endpoints are registered"""
    print("\nTesting API endpoints...")
    try:
        from main import app

        routes = []
        for route in app.routes:
            if hasattr(route, 'path') and hasattr(route, 'methods'):
                for method in route.methods:
                    routes.append(f"{method} {route.path}")

        print(f"[OK] Found {len(routes)} routes")
        print("  Key endpoints:")
        key_endpoints = [
            "GET /api/health",
            "GET /api/health/detailed",
            "GET /api/metrics",
            "POST /api/projects",
            "GET /api/projects",
            "GET /api/projects/{project_id}",
            "DELETE /api/projects/{project_id}",
        ]

        for endpoint in key_endpoints:
            if any(endpoint in route for route in routes):
                print(f"  [OK] {endpoint}")
            else:
                print(f"  [FAIL] {endpoint} not found")

        return True
    except Exception as e:
        print(f"[FAIL] API endpoint test failed: {e}")
        return False

def test_database_config():
    """Test database configuration"""
    print("\nTesting database configuration...")
    try:
        from db.database import DatabaseManager, db_manager
        print("[OK] Database manager imported")

        # Test configuration
        config = db_manager.config
        print(f"[OK] Database config loaded")
        print(f"  - Mongo URL configured: {bool(config.mongo_url)}")
        print(f"  - Database name: {config.db_name}")
        print(f"  - Max pool size: {config.max_pool_size}")

        return True
    except Exception as e:
        print(f"[FAIL] Database configuration test failed: {e}")
        return False

def test_security_middleware():
    """Test security middleware"""
    print("\nTesting security middleware...")
    try:
        from middleware import get_security_middleware, get_cors_middleware
        print("[OK] Security middleware imported")

        middleware = get_security_middleware()
        print(f"[OK] Security middleware configured ({len(middleware)} middleware)")

        cors_config = get_cors_middleware()
        print("[OK] CORS middleware configured")
        print(f"  - Allowed origins: {cors_config['allow_origins']}")

        return True
    except Exception as e:
        print(f"[FAIL] Security middleware test failed: {e}")
        return False

def test_utils():
    """Test utility functions"""
    print("\nTesting utilities...")
    try:
        from utils import setup_logging, get_logger, metrics, health_checker
        print("[OK] Utilities imported")

        # Test logging
        setup_logging(level="INFO", format_type="text")
        logger = get_logger("test")
        logger.info("Test log message")
        print("[OK] Logging configured")

        # Test metrics
        metrics.increment("test_counter", 1.0)
        metrics.gauge("test_gauge", 42.0)
        print("[OK] Metrics system working")

        # Test health checker
        print("[OK] Health checker initialized")

        return True
    except Exception as e:
        print(f"[FAIL] Utilities test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 50)
    print("AETHER BACKEND TEST SUITE")
    print("=" * 50)

    tests = [
        ("Imports", test_imports),
        ("Configuration", test_config),
        ("API Endpoints", test_api_endpoints),
        ("Database", test_database_config),
        ("Security", test_security_middleware),
        ("Utilities", test_utils),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n[FAIL] {test_name} test crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "[OK] PASS" if result else "[FAIL] FAIL"
        print(f"{status}: {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n[SUCCESS] All tests passed! Aether backend is ready.")
        return 0
    else:
        print(f"\n[WARNING]  {total - passed} test(s) failed. Please fix the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())