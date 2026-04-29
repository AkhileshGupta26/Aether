"""
Test configuration and fixtures
"""
import pytest
import asyncio
import inspect
from typing import AsyncGenerator
from unittest.mock import Mock, patch
import sys
import os

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("SUPABASE_URL", "http://127.0.0.1:54321")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")


def pytest_pyfunc_call(pyfuncitem):
    """Run async tests without requiring pytest-asyncio in local installs."""
    testfunction = pyfuncitem.obj
    if not inspect.iscoroutinefunction(testfunction):
        return None

    loop = pyfuncitem.funcargs.get("event_loop") or asyncio.new_event_loop()
    testargs = {
        arg: pyfuncitem.funcargs[arg]
        for arg in pyfuncitem._fixtureinfo.argnames
    }
    loop.run_until_complete(testfunction(**testargs))
    return True


@pytest.fixture(scope="session")
def event_loop() -> AsyncGenerator:
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_settings():
    """Mock application settings"""
    with patch('config.get_settings') as mock:
        settings = Mock()
        settings.mongo_url = "mongodb://localhost:27017"
        settings.db_name = "test_aether"
        settings.frontend_origin = "http://localhost:3000"
        settings.github_oauth_client_id = "test_client_id"
        settings.github_oauth_client_secret = "test_client_secret"
        settings.build_timeout_seconds = 600
        settings.max_debug_iterations = 3
        mock.return_value = settings
        yield settings


@pytest.fixture
def sample_project_data():
    """Sample project data for testing"""
    return {
        "id": "test-project-123",
        "user_id": "test-user-456",
        "name": "Test Project",
        "description": "A test project for unit testing",
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
        "source_files": {},
        "git_repo_url": None,
        "status": "pending"
    }


@pytest.fixture
def sample_agent_log_data():
    """Sample agent log data for testing"""
    return {
        "id": "log-123",
        "project_id": "test-project-123",
        "agent": "architect",
        "content": "Test log message",
        "timestamp": "2024-01-01T00:00:00Z",
        "created_at": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def mock_mongo_database():
    """Mock MongoDB database"""
    db = Mock()
    db.projects = Mock()
    db.agent_logs = Mock()
    db.status_checks = Mock()
    db.migrations = Mock()
    return db


@pytest.fixture
def mock_supabase_response():
    """Mock Supabase response"""
    response = Mock()
    response.data = []
    response.error = None
    return response


@pytest.fixture
def clean_environment():
    """Clean environment variables for testing"""
    # Save original environment
    original_env = os.environ.copy()

    # Set test environment
    os.environ["ENVIRONMENT"] = "test"
    os.environ["MONGO_URL"] = "mongodb://localhost:27017"
    os.environ["DB_NAME"] = "test_aether"

    yield

    # Restore original environment
    os.environ.clear()
    os.environ.update(original_env)
