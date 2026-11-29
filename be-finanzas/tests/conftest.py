import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["CORS_ORIGINS"] = "http://localhost:3000"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

TEST_EMAIL = "tester@example.com"
TEST_PASSWORD = "test-password-123"
TEST_NAME = "Test User"


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/auth/register",
            json={
                "email": TEST_EMAIL,
                "full_name": TEST_NAME,
                "password": TEST_PASSWORD,
            },
        )
        assert response.status_code == 201, response.text
        yield test_client
    Base.metadata.drop_all(bind=engine)
