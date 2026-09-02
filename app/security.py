import datetime
import secrets

import httpx2
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from slowapi import Limiter
from slowapi.util import get_remote_address

from .config import settings

# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
oauth2_scheme = HTTPBearer()

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

_rates_cache = {
    "data": None,
    "timestamp": None,
    "cache_duration": datetime.timedelta(minutes=15),  # Кэш на 15 минут
}

USERS_DATA = [
    {
        "username": "admin",
        "password": "adminpass",  # В продакшене пароли должны быть хешированы!
        "roles": ["admin"],
        "full_name": "Admin User",
        "email": "admin@example.com",
        "disabled": False,
    },
    {
        "username": "user",
        "password": "userpass",
        "roles": ["user"],
        "full_name": "Regular User",
        "email": "user@example.com",
        "disabled": False,
    },
]

limiter = Limiter(key_func=get_remote_address)


async def get_all_currencies():
    if (
        _rates_cache["data"] is not None
        and _rates_cache["timestamp"] is not None
        and datetime.datetime.now(datetime.UTC) - _rates_cache["timestamp"]
        < _rates_cache["cache_duration"]
    ):
        return _rates_cache["data"]

    async with httpx2.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(settings.CURRENCIES_URL)
            response.raise_for_status()
            data = response.json()
            data["Valute"]["RUB"] = {
                "ID": "R00000",
                "NumCode": "643",
                "CharCode": "RUB",
                "Nominal": 1,
                "Name": "Российский рубль",
                "Value": 1.0,
                "Previous": 1.0,
            }
            # Сохраняем в кэш
            _rates_cache["data"] = data
            _rates_cache["timestamp"] = datetime.datetime.now(datetime.UTC)
            return data
        except httpx2.HTTPError as e:
            raise HTTPException(
                status_code=502, detail=f"Ошибка при обращении к ЦБ РФ: {e!s}"
            )
        except Exception as e:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=f"Неожиданная ошибка: {e!s}")


def create_jwt_token(data: dict):
    to_encode = data.copy()
    expire = datetime.datetime.now(datetime.UTC) + datetime.timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_user_from_token(token: HTTPAuthorizationCredentials = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(
            token.credentials, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload.get(
            "sub"
        )  # извлекаем утверждение о пользователе (subject); можем также использовать другие данные, например, "iss" (issuer) или "exp" (expiration time)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            498, "Токен просрочен"
        )  # логика обработки ошибки истечения срока действия токена
    except jwt.InvalidTokenError:
        raise HTTPException(
            401, "Ошибка декодирования токена"
        )  # логика обработки ошибки декодирования токена


def get_user(username: str):
    """
    Функция для поиска пользователя по имени пользователя.
    В реальном проекте это должно быть запросом к базе данных.
    """
    for user in USERS_DATA:
        if secrets.compare_digest(user.get("username", ""), username):
            return user
    return None
