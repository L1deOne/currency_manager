from fastapi import FastAPI, HTTPException, Depends, Request
from app.schemas import *
import requests 
import xml.etree.ElementTree as ET
import httpx2
from decimal import Decimal
from app.security import *
from app.routers.currencies import currenciesroute
from slowapi import _rate_limit_exceeded_handler

app = FastAPI(title='API currency')

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(currenciesroute, prefix="/currencies")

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

@app.get('/health', response_model=Message)
async def health_check():
    return {"message":"ok"}



        

