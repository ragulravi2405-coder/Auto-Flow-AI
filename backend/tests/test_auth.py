import pytest


@pytest.mark.asyncio
async def test_register_login_and_me(client):
    register_res = await client.post(
        "/api/auth/register",
        json={
            "name": "Alice Founder",
            "email": "alice@company.com",
            "password": "SecurePass123!",
            "department": "Operations",
            "role": "employee",
        },
    )
    assert register_res.status_code == 201
    data = register_res.json()
    assert "access_token" in data
    # First registered user is promoted to admin
    assert data["user"]["role"] == "admin"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]

    # Duplicate email returns 409
    dup_res = await client.post(
        "/api/auth/register",
        json={
            "name": "Alice Clone",
            "email": "alice@company.com",
            "password": "SecurePass123!",
            "department": "Operations",
        },
    )
    assert dup_res.status_code == 409

    # Login succeeds
    login_res = await client.post(
        "/api/auth/login",
        json={"email": "alice@company.com", "password": "SecurePass123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Protected /me endpoint works
    me_res = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "alice@company.com"


@pytest.mark.asyncio
async def test_protected_route_requires_auth_and_rbac(client, auth_headers):
    unauth = await client.get("/api/auth/me")
    assert unauth.status_code == 401

    # Register second user as employee
    emp_res = await client.post(
        "/api/auth/register",
        json={
            "name": "Bob Employee",
            "email": "bob@company.com",
            "password": "EmployeePass123!",
            "department": "Support",
            "role": "employee",
        },
    )
    assert emp_res.status_code == 201
    emp_data = emp_res.json()
    assert emp_data["user"]["role"] == "employee"
    emp_headers = {"Authorization": f"Bearer {emp_data['access_token']}"}

    # Employee cannot change roles
    forbidden = await client.patch(
        f"/api/auth/users/{emp_data['user']['id']}/role",
        json={"role": "admin"},
        headers=emp_headers,
    )
    assert forbidden.status_code == 403

    # Admin can update employee role
    promoted = await client.patch(
        f"/api/auth/users/{emp_data['user']['id']}/role",
        json={"role": "admin"},
        headers=auth_headers,
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "admin"


@pytest.mark.asyncio
async def test_profile_and_password_change(client, auth_headers):
    patch_res = await client.patch(
        "/api/auth/me",
        json={"name": "Admin Updated", "department": "Finance"},
        headers=auth_headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Admin Updated"
    assert patch_res.json()["department"] == "Finance"

    pw_res = await client.post(
        "/api/auth/change-password",
        json={
            "current_password": "StrongPassword123!",
            "new_password": "NewStrongPassword456!",
        },
        headers=auth_headers,
    )
    assert pw_res.status_code == 200

    relogin = await client.post(
        "/api/auth/login",
        json={"email": "admin@autoflow.ai", "password": "NewStrongPassword456!"},
    )
    assert relogin.status_code == 200
