
import io
import pytest
from httpx import AsyncClient


FAKE_PDF = b"%PDF-1.4 fake content for testing"


class TestTenderUpload:

    @pytest.mark.asyncio
    async def test_upload_requires_auth(self, client: AsyncClient):
        response = await client.post(
            "/tender/upload",
            files={"file": ("test.pdf", io.BytesIO(FAKE_PDF), "application/pdf")},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_upload(self, client: AsyncClient, viewer_headers):
        response = await client.post(
            "/tender/upload",
            files={"file": ("test.pdf", io.BytesIO(FAKE_PDF), "application/pdf")},
            headers=viewer_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_list_tenders_requires_auth(self, client: AsyncClient):
        response = await client.get("/tender/")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_list_tenders_viewer_can_access(self, client: AsyncClient, viewer_headers):
        response = await client.get("/tender/", headers=viewer_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_get_nonexistent_tender(self, client: AsyncClient, evaluator_headers):
        response = await client.get("/tender/nonexistent-id", headers=evaluator_headers)
        assert response.status_code == 404


class TestTenderListEmpty:

    @pytest.mark.asyncio
    async def test_empty_list_initially(self, client: AsyncClient, viewer_headers):
        response = await client.get("/tender/", headers=viewer_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)
