from decimal import Decimal

import pytest

# ==========================================
# ТЕСТЫ
# ==========================================


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"message": "ok"}


# --- Тесты Регистрации ---


@pytest.mark.asyncio
async def test_register_success(client):
    response = await client.post(
        "/register", json={"username": "newuser", "password": "pass123"}
    )
    assert response.status_code == 201
    assert response.json()["message"] == "New user created"


@pytest.mark.asyncio
async def test_register_duplicate(client):
    await client.post("/register", json={"username": "dupuser", "password": "pass123"})
    response = await client.post(
        "/register", json={"username": "dupuser", "password": "pass123"}
    )
    assert response.status_code == 409
    assert "существует" in response.json()["detail"]


# --- Тесты Логина ---


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post(
        "/register", json={"username": "loginuser", "password": "pass123"}
    )
    response = await client.post(
        "/login", json={"username": "loginuser", "password": "pass123"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["payload"]["sub"] == "loginuser"


@pytest.mark.asyncio
async def test_login_user_not_found(client):
    response = await client.post(
        "/login", json={"username": "ghost", "password": "pass123"}
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post(
        "/register", json={"username": "wrongpass", "password": "pass123"}
    )
    response = await client.post(
        "/login", json={"username": "wrongpass", "password": "badpass"}
    )
    assert response.status_code == 401


# --- Тесты Валют (Требуют авторизации) ---


@pytest.mark.asyncio
async def test_get_currencies_unauthorized(client, mock_currencies):
    """Проверяем, что без токена доступ запрещен"""
    response = await client.get("/currencies/")
    assert response.status_code in [
        401,
        403,
    ]  # Зависит от реализации get_user_from_token


@pytest.mark.asyncio
async def test_get_currencies_success(client, auth_headers, mock_currencies):
    response = await client.get("/currencies/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "Date" in data
    assert "Valute" in data
    assert "USD" in data["Valute"]


@pytest.mark.asyncio
async def test_get_currency_rate_success(client, auth_headers, mock_currencies):
    response = await client.get(
        "/currencies/rates/usd", headers=auth_headers
    )  # Проверка case-insensitive
    assert response.status_code == 200
    data = response.json()
    assert data["Value"] == 90.50


@pytest.mark.asyncio
async def test_get_currency_rate_not_found(client, auth_headers, mock_currencies):
    response = await client.get("/currencies/rates/XYZ", headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_convert_currency_success(client, auth_headers, mock_currencies):
    payload = {"from_currency": "USD", "to_currency": "EUR", "amount": 100}
    response = await client.post(
        "/currencies/convert", json=payload, headers=auth_headers
    )

    assert response.status_code == 200
    data = response.json()
    assert data["from_currency"] == "USD"
    assert data["to_currency"] == "EUR"
    assert data["amount"] == 100

    # Проверка математики: (90.5 / 1) / (98.2 / 1) * 100 = 92.1588...
    expected_result = (Decimal("90.50") / Decimal("98.20")) * Decimal(100)
    assert float(data["result"]) == pytest.approx(float(expected_result), rel=1e-4)


@pytest.mark.asyncio
async def test_convert_currency_from_not_found(client, auth_headers, mock_currencies):
    payload = {"from_currency": "XYZ", "to_currency": "USD", "amount": 10}
    response = await client.post(
        "/currencies/convert", json=payload, headers=auth_headers
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_convert_currency_to_not_found(client, auth_headers, mock_currencies):
    payload = {"from_currency": "USD", "to_currency": "XYZ", "amount": 10}
    response = await client.post(
        "/currencies/convert", json=payload, headers=auth_headers
    )
    assert response.status_code == 404
