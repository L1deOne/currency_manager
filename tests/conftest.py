import datetime
from unittest.mock import MagicMock

# 1. Создаем фейковый экземпляр лимитера, который ничего не делает
fake_limiter = MagicMock()
# Его метод .limit просто возвращает оригинальную функцию без оберток
fake_limiter.limit = lambda *args, **kwargs: lambda func: func

# 2. Подменяем класс Limiter в библиотеке slowapi ДО импорта нашего main
import slowapi

slowapi.Limiter = lambda *args, **kwargs: fake_limiter

# 3. Теперь импортируем наше приложение. Оно получит фейковый лимитер .
import pytest
from httpx2 import ASGITransport, AsyncClient

from app.security import USERS_DATA, get_all_currencies
from main import app

# ==========================================
# FIXTURES
# ==========================================


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture(autouse=True)
def clear_users_data():
    USERS_DATA.clear()
    yield
    USERS_DATA.clear()


@pytest.fixture
def mock_currencies():
    mock_data = {
        "Date": datetime.date(2026, 8, 24),
        "Timestamp": 1724457600,
        "Valute": {
            "USD": {
                "ID": "R01235",  # Обязательное поле str
                "NumCode": "840",  # Обязательное поле str
                "CharCode": "USD",  # Обязательное поле str
                "Nominal": 1,  # Обязательное поле int
                "Name": "Доллар США",  # Обязательное поле str
                "Value": 90.50,  # Обязательное поле float
                "Previous": 90.10,  # Обязательное поле float
            },
            "EUR": {
                "ID": "R01239",
                "NumCode": "978",
                "CharCode": "EUR",
                "Nominal": 1,
                "Name": "Евро",
                "Value": 98.20,
                "Previous": 97.80,
            },
        },
    }
    app.dependency_overrides[get_all_currencies] = lambda: mock_data
    yield mock_data
    app.dependency_overrides.clear()


@pytest.fixture
async def auth_headers(client):
    await client.post(
        "/register", json={"username": "testuser", "password": "testpass"}
    )
    response = await client.post(
        "/login", json={"username": "testuser", "password": "testpass"}
    )
    # Теперь здесь не будет KeyError, потому что регистрация и логин пройдут успешно
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
