import pytest
from unittest.mock import patch
from httpx import AsyncClient


API_KEY = "test-key"

# Валидные данные заказа, используемые в нескольких тестах
VALID_PAYLOAD = {
    "order_number": "ORD-001",
    "customer_name": "Test Customer",
    "items": [{"product_code": "P001", "quantity": 2, "price": 100.0}],
    "total": 200.0,
}


@pytest.mark.asyncio
async def test_missing_api_key(client: AsyncClient):
    """Тест: запрос без API-ключа должен вернуть 401."""
    response = await client.post("/api/v1/integrate", json=VALID_PAYLOAD)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_invalid_api_key(client: AsyncClient):
    """Тест: запрос с неверным API-ключом должен вернуть 401."""
    response = await client.post(
        "/api/v1/integrate",
        json=VALID_PAYLOAD,
        headers={"api-key": "wrong-key"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_invalid_json_body(client: AsyncClient):
    """Тест: запрос с невалидным JSON должен вернуть 422."""
    response = await client.post(
        "/api/v1/integrate",
        json={"invalid": "data"},
        headers={"api-key": API_KEY},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_successful_integration(client: AsyncClient):
    """Тест: успешная интеграция (1С ответила 200) должна вернуть status=success."""
    with patch("app.services.integrator.send_to_1c") as mock_send:
        mock_send.return_value = (200, "<Response>OK</Response>")

        response = await client.post(
            "/api/v1/integrate",
            json=VALID_PAYLOAD,
            headers={"api-key": API_KEY},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "request_id" in data


@pytest.mark.asyncio
async def test_integration_1c_error(client: AsyncClient):
    """Тест: если 1С вернула 500, запись в аудите должна иметь status=error."""
    with patch("app.services.integrator.send_to_1c") as mock_send:
        mock_send.return_value = (500, "Internal Server Error")

        response = await client.post(
            "/api/v1/integrate",
            json=VALID_PAYLOAD,
            headers={"api-key": API_KEY},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "error"
    assert "request_id" in data


@pytest.mark.asyncio
async def test_get_status_not_found(client: AsyncClient):
    """Тест: запрос статуса несуществующего ID должен вернуть 404."""
    response = await client.get(
        "/api/v1/status/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_status_success(client: AsyncClient):
    """Тест: после успешной интеграции эндпоинт статуса должен вернуть корректные данные."""
    with patch("app.services.integrator.send_to_1c") as mock_send:
        mock_send.return_value = (200, "<Response>OK</Response>")
        post_resp = await client.post(
            "/api/v1/integrate",
            json=VALID_PAYLOAD,
            headers={"api-key": API_KEY},
        )

    request_id = post_resp.json()["request_id"]

    response = await client.get(f"/api/v1/status/{request_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["request_id"] == request_id
    assert data["status"] == "success"
    assert data["response_status"] == 200
