import pytest


@pytest.mark.asyncio
async def test_create_endpoint(client):
    resp = await client.post(
        "/api/v1/endpoints/",
        json={"url": "https://example.com/webhook", "description": "Test"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["url"] == "https://example.com/webhook"
    assert data["is_active"] is True
    assert data["failure_count"] == 0


@pytest.mark.asyncio
async def test_list_endpoints(client):
    await client.post("/api/v1/endpoints/", json={"url": "https://example.com/1"})
    await client.post("/api/v1/endpoints/", json={"url": "https://example.com/2"})
    resp = await client.get("/api/v1/endpoints/")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_create_endpoint_with_filters(client):
    resp = await client.post(
        "/api/v1/endpoints/",
        json={
            "url": "https://example.com/webhook",
            "filter_event_types": ["order.created", "order.updated"],
        },
    )
    assert resp.status_code == 201
    assert resp.json()["filter_event_types"] == ["order.created", "order.updated"]


@pytest.mark.asyncio
async def test_recover_endpoint(client):
    create = await client.post("/api/v1/endpoints/", json={"url": "https://example.com/wh"})
    ep_id = create.json()["id"]
    resp = await client.post(f"/api/v1/endpoints/{ep_id}/recover")
    assert resp.status_code == 200
    assert resp.json()["is_active"] is True
    assert resp.json()["failure_count"] == 0


@pytest.mark.asyncio
async def test_endpoint_stats(client):
    create = await client.post("/api/v1/endpoints/", json={"url": "https://example.com/wh"})
    ep_id = create.json()["id"]
    resp = await client.get(f"/api/v1/endpoints/{ep_id}/stats")
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["total_attempts"] == 0
    assert stats["success_rate"] == 0.0
