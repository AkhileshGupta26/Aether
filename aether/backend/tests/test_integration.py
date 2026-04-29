"""
Integration tests for the API
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import asyncio


@pytest.fixture
def integration_client():
    """Test client for integration tests"""
    from main import app
    return TestClient(app)


@pytest.fixture
def mock_mongo_client():
    """Mock MongoDB client"""
    with patch('motor.motor_asyncio.AsyncIOMotorClient') as mock:
        client = Mock()
        mock.return_value = client
        yield client


@pytest.fixture
def mock_supabase_client():
    """Mock Supabase client"""
    with patch('db.supabase_client.get_service_client') as mock:
        client = Mock()
        mock.return_value = client
        yield client


class TestProjectWorkflow:
    """Integration tests for complete project workflow"""

    @pytest.mark.asyncio
    async def test_complete_project_lifecycle(self, integration_client, mock_supabase_client):
        """Test complete project lifecycle: create, read, update, delete"""
        user_id = "test-user-123"

        # Setup mock responses
        project_data = {
            "id": "project-123",
            "user_id": user_id,
            "name": "Integration Test Project",
            "description": "A project for integration testing",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }

        # Create project
        mock_supabase_client.table.return_value.insert.return_value.execute.return_value.data = [project_data]
        create_response = integration_client.post(
            "/api/projects",
            json={"name": "Integration Test Project", "description": "A project for integration testing"},
            headers={"Authorization": f"Bearer {user_id}"}
        )
        assert create_response.status_code == 201
        created_project = create_response.json()
        assert created_project["id"] == "project-123"

        # Get project
        mock_supabase_client.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value.data = [project_data]
        mock_supabase_client.table.return_value.select.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value.data = []

        get_response = integration_client.get(
            f"/api/projects/{created_project['id']}",
            headers={"Authorization": f"Bearer {user_id}"}
        )
        assert get_response.status_code == 200
        retrieved_project = get_response.json()
        assert retrieved_project["id"] == created_project["id"]

        # List projects
        mock_supabase_client.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value.data = [project_data]
        list_response = integration_client.get(
            "/api/projects",
            headers={"Authorization": f"Bearer {user_id}"}
        )
        assert list_response.status_code == 200
        projects = list_response.json()
        assert len(projects) >= 1

        # Delete project
        mock_supabase_client.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value.data = [project_data]
        delete_response = integration_client.delete(
            f"/api/projects/{created_project['id']}",
            headers={"Authorization": f"Bearer {user_id}"}
        )
        assert delete_response.status_code == 200


class TestHealthEndpoints:
    """Integration tests for health check endpoints"""

    def test_basic_health_check(self, integration_client):
        """Test basic health check endpoint"""
        response = integration_client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] is True
        assert "timestamp" in data
        assert "version" in data

    def test_detailed_health_check(self, integration_client):
        """Test detailed health check endpoint"""
        response = integration_client.get("/api/health/detailed")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert "checks" in data


class TestMetricsEndpoints:
    """Integration tests for metrics endpoints"""

    def test_get_metrics(self, integration_client):
        """Test metrics endpoint"""
        response = integration_client.get("/api/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "counters" in data
        assert "gauges" in data
        assert "histograms" in data
        assert "timestamp" in data

    def test_reset_metrics(self, integration_client):
        """Test metrics reset endpoint"""
        response = integration_client.post("/api/metrics/reset")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "metrics reset"


class TestErrorHandling:
    """Integration tests for error handling"""

    def test_404_endpoint(self, integration_client):
        """Test 404 error for non-existent endpoint"""
        response = integration_client.get("/api/nonexistent")
        assert response.status_code == 404

    def test_method_not_allowed(self, integration_client):
        """Test method not allowed error"""
        response = integration_client.put("/api/projects")
        assert response.status_code == 405

    def test_invalid_json(self, integration_client):
        """Test invalid JSON in request body"""
        response = integration_client.post(
            "/api/projects",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422


class TestSecurityHeaders:
    """Integration tests for security headers"""

    def test_security_headers_present(self, integration_client):
        """Test that security headers are present in responses"""
        response = integration_client.get("/api/health")
        assert response.status_code == 200

        headers = response.headers
        assert "X-Content-Type-Options" in headers
        assert "X-Frame-Options" in headers
        assert "X-XSS-Protection" in headers
        assert "Strict-Transport-Security" in headers


class TestRateLimiting:
    """Integration tests for rate limiting"""

    def test_rate_limiting(self, integration_client):
        """Test that rate limiting is enforced"""
        # Make multiple rapid requests
        responses = []
        for _ in range(105):  # Exceed default limit of 100
            response = integration_client.get("/api/health")
            responses.append(response)

        # Check that some requests were rate limited
        rate_limited = any(r.status_code == 429 for r in responses)
        assert rate_limited, "Expected some requests to be rate limited"