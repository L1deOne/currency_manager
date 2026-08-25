from fastapi import FastAPI, HTTPException, Response, Cookie, status, Depends, Header, Request
from pydantic import BaseModel
import jwt
from passlib.context import CryptContext
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import datetime

import secrets
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
oauth2_scheme = HTTPBearer()

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")



ACCESS_TOKEN_EXPIRE_MINUTES = 15

app = FastAPI(title='Training FastAPI')
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# Обработчик ошибки превышения лимита
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

class Credentials(BaseModel):
    username: str
    password: str

class Profile(BaseModel):
    username: str
    age: int
    city: str
    penis_size: float

class Message(BaseModel):
    message: str


USERS_DATA = [
    {
        "username": "admin",
        "password": "adminpass",  # В продакшене пароли должны быть хешированы!
        "roles": ["admin"],
        "full_name": "Admin User",
        "email": "admin@example.com",
        "disabled": False
    },
    {
        "username": "user",
        "password": "userpass",
        "roles": ["user"],
        "full_name": "Regular User",
        "email": "user@example.com",
        "disabled": False
    },
]
SECRET_KEY = "liRes9CYcanWsJzB4sTUWPIuqgKoZPLY"
ALGORITHM = "HS256"

def create_jwt_token(data: dict):
    to_encode = data.copy()
    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_user_from_token(token: HTTPAuthorizationCredentials = Depends(oauth2_scheme)):
    try:
        print(token)
        payload = jwt.decode(token.credentials, SECRET_KEY, algorithms=[ALGORITHM]) 
        print(2) # декодируем токен
        return payload.get("sub")  # извлекаем утверждение о пользователе (subject); можем также использовать другие данные, например, "iss" (issuer) или "exp" (expiration time)
    except jwt.ExpiredSignatureError:
        raise HTTPException(498, "Токен просрочен")   # логика обработки ошибки истечения срока действия токена
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Ошибка декодирования токена")  # логика обработки ошибки декодирования токена


def get_user(username: str):
    """
    Функция для поиска пользователя по имени пользователя. 
    В реальном проекте это должно быть запросом к базе данных.
    """
    for user in USERS_DATA:
        if secrets.compare_digest(user.get("username", ""), username):
            return user
    return None

@app.post("/register", response_model=Message, status_code=201)
@limiter.limit("1/minute")
async def register(request: Request, cred: Credentials):
    user = get_user(cred.username) 
    if user is None:
        hashed_password = pwd_context.hash(cred.password)
        USERS_DATA.append({"username":cred.username, "hashed_password":hashed_password})
        return Message(message="New user created")
    raise HTTPException(409, "Пользователь уже существует")
    

@app.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, cred: Credentials):
    user = get_user(cred.username)
    if user is None:
        raise HTTPException(404, 'Пользователь не найден')
    if pwd_context.verify(cred.password, user.get("hashed_password")):
        payload = {"sub": user["username"]}
        token = create_jwt_token(payload)
        return {"access_token": token, "payload": payload}
    raise HTTPException(401, "Неверный пароль")

@app.get("/protected_resource")
async def protected_resourse(current_user: str = Depends(get_user_from_token)):
    return True




