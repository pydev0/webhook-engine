import pytest


@pytest.mark.asyncio
async def test_create_application(client):
    resp = await client.post("/api/v1/applications/", json={"name": "My App"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My App"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_applications(client):
    await client.post("/api/v1/applications/", json={"name": "App1"})
    await client.post("/api/v1/applications/", json={"name": "App2"})
    resp = await client.get("/api/v1/applications/")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_get_application(client):
    create = await client.post("/api/v1/applications/", json={"name": "TestApp"})
    app_id = create.json()["id"]
    resp = await client.get(f"/api/v1/applications/{app_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "TestApp"


@pytest.mark.asyncio
async def test_update_application(client):
    create = await client.post("/api/v1/applications/", json={"name": "Old"})
    app_id = create.json()["id"]
    resp = await client.patch(f"/api/v1/applications/{app_id}", json={"name": "New"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"


@pytest.mark.asyncio
async def test_delete_application(client):
    create = await client.post("/api/v1/applications/", json={"name": "ToDelete"})
    app_id = create.json()["id"]
    resp = await client.delete(f"/api/v1/applications/{app_id}")
    assert resp.status_code == 204
    resp = await client.get(f"/api/v1/applications/{app_id}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_nonexistent_application(client):
    resp = await client.get("/api/v1/applications/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
