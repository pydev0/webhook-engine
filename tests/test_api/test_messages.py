from unittest.mock import patch

import pytest


@pytest.mark.asyncio
async def test_create_message(client):
    # Create an endpoint first
    await client.post("/api/v1/endpoints/", json={"url": "https://example.com/wh"})

    with patch("app.api.v1.messages.deliver_webhook") as mock_deliver:
        mock_deliver.delay = lambda *a, **kw: None
        resp = await client.post(
            "/api/v1/messages/",
            json={"event_type": "order.created", "payload": {"order_id": "123"}},
        )
    assert resp.status_code == 201
    data = resp.json()
    assert data["event_type"] == "order.created"
    assert data["payload"]["order_id"] == "123"


@pytest.mark.asyncio
async def test_create_message_idempotency(client):
    await client.post("/api/v1/endpoints/", json={"url": "https://example.com/wh"})

    with patch("app.api.v1.messages.deliver_webhook") as mock_deliver:
        mock_deliver.delay = lambda *a, **kw: None
        resp1 = await client.post(
            "/api/v1/messages/",
            json={
                "event_type": "order.created",
                "payload": {"id": "1"},
                "idempotency_key": "idem-1",
            },
        )
        resp2 = await client.post(
            "/api/v1/messages/",
            json={
                "event_type": "order.created",
                "payload": {"id": "1"},
                "idempotency_key": "idem-1",
            },
        )
    assert resp1.json()["id"] == resp2.json()["id"]


@pytest.mark.asyncio
async def test_list_messages(client):
    with patch("app.api.v1.messages.deliver_webhook") as mock_deliver:
        mock_deliver.delay = lambda *a, **kw: None
        await client.post(
            "/api/v1/messages/",
            json={"event_type": "test.event", "payload": {}},
        )
    resp = await client.get("/api/v1/messages/")
    assert resp.status_code == 200
