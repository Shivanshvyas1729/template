import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth import User, get_current_user


@pytest.fixture
def client():
    # Unauthenticated client (used to verify routes reject missing tokens)
    app.dependency_overrides.clear()
    return TestClient(app)


@pytest.fixture
def auth_client():
    # Mocked regular logged-in user (no real DB or JWT needed for route tests)
    app.dependency_overrides[get_current_user] = lambda: User(username="alice", role="user")
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def admin_client():
    # Mocked admin user for testing RBAC-protected routes
    app.dependency_overrides[get_current_user] = lambda: User(username="boss", role="admin")
    yield TestClient(app)
    app.dependency_overrides.clear()
