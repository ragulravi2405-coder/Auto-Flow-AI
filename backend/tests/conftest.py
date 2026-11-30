import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app.database import get_db
from app.main import create_app


@pytest_asyncio.fixture
async def mock_db():
    client = AsyncMongoMockClient()
    db = client["autoflow_ai_test"]
    await db.users.create_index("email", unique=True)
    yield db
    client.close()


@pytest_asyncio.fixture
async def client(mock_db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: mock_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_headers(client):
    res = await client.post(
        "/api/auth/register",
        json={
            "name": "Admin User",
            "email": "admin@autoflow.ai",
            "password": "StrongPassword123!",
            "department": "Engineering",
            "role": "admin",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
