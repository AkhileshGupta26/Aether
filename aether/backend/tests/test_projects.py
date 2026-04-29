"""
Unit tests for project routes
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from datetime import datetime, timezone


@pytest.fixture
def mock_db():
    """Mock database client"""
    with patch('db.supabase_client.get_service_client') as mock:
        client = Mock()
        mock.return_value = client
        yield client


@pytest.fixture
def mock_user():
    """Mock authenticated user"""
    return "test-user-id"


@pytest.fixture
def client():
    """Test client for FastAPI app"""
    from main import app
    return TestClient(app)


class TestCreateProject:
    """Tests for project creation endpoint"""

    def test_create_project_success(self, client, mock_db, mock_user):
        """Test successful project creation"""
        # Setup mock response
        mock_db.table.return_value.insert.return_value.execute.return_value.data = [{
            "id": "project-123",
            "user_id": mock_user,
            "name": "Test Project",
            "description": "A test project",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }]

        # Make request
        response = client.post(
            "/api/projects",
            json={"name": "Test Project", "description": "A test project"},
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        # Assertions
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Project"
        assert data["description"] == "A test project"
        assert data["id"] == "project-123"

    def test_create_project_unauthorized(self, client):
        """Test project creation without authentication"""
        response = client.post(
            "/api/projects",
            json={"name": "Test Project", "description": "A test project"}
        )

        assert response.status_code == 401

    def test_create_project_invalid_data(self, client, mock_user):
        """Test project creation with invalid data"""
        response = client.post(
            "/api/projects",
            json={"name": ""},  # Empty name should fail validation
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        assert response.status_code == 422


class TestListProjects:
    """Tests for listing projects endpoint"""

    def test_list_projects_success(self, client, mock_db, mock_user):
        """Test successful project listing"""
        # Setup mock response
        mock_db.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value.data = [
            {
                "id": "project-1",
                "user_id": mock_user,
                "name": "Project 1",
                "description": "First project",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
            {
                "id": "project-2",
                "user_id": mock_user,
                "name": "Project 2",
                "description": "Second project",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        ]

        # Make request
        response = client.get(
            "/api/projects",
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["name"] == "Project 1"
        assert data[1]["name"] == "Project 2"

    def test_list_projects_empty(self, client, mock_db, mock_user):
        """Test listing projects when user has none"""
        # Setup mock response
        mock_db.table.return_value.select.return_value.eq.return_value.order.return_value.execute.return_value.data = []

        # Make request
        response = client.get(
            "/api/projects",
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0


class TestGetProject:
    """Tests for getting a single project"""

    def test_get_project_success(self, client, mock_db, mock_user):
        """Test successful project retrieval"""
        project_id = "project-123"

        # Setup mock responses
        mock_db.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value.data = [{
            "id": project_id,
            "user_id": mock_user,
            "name": "Test Project",
            "description": "A test project",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }]

        mock_db.table.return_value.select.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value.data = []

        # Make request
        response = client.get(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == project_id
        assert data["name"] == "Test Project"

    def test_get_project_not_found(self, client, mock_db, mock_user):
        """Test getting non-existent project"""
        project_id = "non-existent"

        # Setup mock response
        mock_db.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value.data = []

        # Make request
        response = client.get(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        # Assertions
        assert response.status_code == 404


class TestDeleteProject:
    """Tests for deleting a project"""

    def test_delete_project_success(self, client, mock_db, mock_user):
        """Test successful project deletion"""
        project_id = "project-123"

        # Setup mock response
        mock_db.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value.data = [{
            "id": project_id,
            "user_id": mock_user,
        }]

        # Make request
        response = client.delete(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        # Assertions
        assert response.status_code == 200

    def test_delete_project_not_found(self, client, mock_db, mock_user):
        """Test deleting non-existent project"""
        project_id = "non-existent"

        # Setup mock response
        mock_db.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value.data = []

        # Make request
        response = client.delete(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {mock_user}"}
        )

        # Assertions
        assert response.status_code == 404