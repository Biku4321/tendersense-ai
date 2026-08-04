import pytest
import pytest_asyncio
from httpx import AsyncClient


class TestRegister:

    @pytest.mark.asyncio
    async def test_register_success(self, client: AsyncClient):
        response = await client.post("/auth/register", json={
            "email": "newuser@test.com",
            "full_name": "New User",
            "password": "password123",
            "role": "evaluator",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@test.com"
        assert data["role"] == "evaluator"
        assert "id" in data
        assert "password" not in data
        assert "hashed_password" not in data

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client: AsyncClient):
        payload = {
            "email": "duplicate@test.com",
            "full_name": "User One",
            "password": "pass123",
            "role": "evaluator",
        }
        await client.post("/auth/register", json=payload)
        response = await client.post("/auth/register", json=payload)
        assert response.status_code == 409
        assert "already registered" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_register_invalid_email(self, client: AsyncClient):
        response = await client.post("/auth/register", json={
            "email": "not-an-email",
            "full_name": "User",
            "password": "pass123",
        })
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_register_invalid_role(self, client: AsyncClient):
        """Invalid role → 400."""
        response = await client.post("/auth/register", json={
            "email": "user@test.com",
            "full_name": "User",
            "password": "pass123",
            "role": "superuser",
        })
        assert response.status_code == 400


class TestLogin:

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient, evaluator_user):
        response = await client.post("/auth/login", json={
            "email": "evaluator@test.com",
            "password": "eval123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["role"] == "evaluator"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient, evaluator_user):
        response = await client.post("/auth/login", json={
            "email": "evaluator@test.com",
            "password": "wrongpassword",
        })
        assert response.status_code == 401
        assert "Invalid email or password" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client: AsyncClient):
        response = await client.post("/auth/login", json={
            "email": "nobody@test.com",
            "password": "anything",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_inactive_user(self, client: AsyncClient, db_session, evaluator_user):
        evaluator_user.is_active = False
        await db_session.flush()

        response = await client.post("/auth/login", json={
            "email": "evaluator@test.com",
            "password": "eval123",
        })
        assert response.status_code == 403


class TestMe:

    @pytest.mark.asyncio
    async def test_me_authenticated(self, client: AsyncClient, evaluator_headers, evaluator_user):
        response = await client.get("/auth/me", headers=evaluator_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "evaluator@test.com"
        assert data["role"] == "evaluator"

    @pytest.mark.asyncio
    async def test_me_unauthenticated(self, client: AsyncClient):
        response = await client.get("/auth/me")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_me_invalid_token(self, client: AsyncClient):
        response = await client.get(
            "/auth/me",
            headers={"Authorization": "Bearer garbage.token.here"}
        )
        assert response.status_code in (401, 403)


class TestRBAC:

    @pytest.mark.asyncio
    async def test_admin_can_list_users(self, client: AsyncClient, admin_headers):
        response = await client.get("/auth/users", headers=admin_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_evaluator_cannot_list_users(self, client: AsyncClient, evaluator_headers):
        response = await client.get("/auth/users", headers=evaluator_headers)
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_viewer_cannot_list_users(self, client: AsyncClient, viewer_headers):
        response = await client.get("/auth/users", headers=viewer_headers)
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_refresh_token(self, client: AsyncClient, evaluator_user):
        login_resp = await client.post("/auth/login", json={
            "email": "evaluator@test.com",
            "password": "eval123",
        })
        refresh_token = login_resp.json()["refresh_token"]

        refresh_resp = await client.post("/auth/refresh", json={
            "refresh_token": refresh_token
        })
        assert refresh_resp.status_code == 200
        assert "access_token" in refresh_resp.json()
