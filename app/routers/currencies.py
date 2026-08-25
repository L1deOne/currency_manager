from fastapi import APIRouter, Depends
from app.schemas import *
import requests 
import xml.etree.ElementTree as ET
import httpx2
from decimal import Decimal
from app.security import *

currenciesroute = APIRouter(dependencies=[Depends(get_user_from_token)])

@currenciesroute.get("/",  response_model=AllCurrenciesResponse)
async def get_currencies(rates_data: dict = Depends(get_all_currencies)):
    return {
        "Date": rates_data["Date"],
        "Timestamp": rates_data["Timestamp"],
        "Valute": rates_data["Valute"]
    }

@currenciesroute.get("/rates/{currency_code}", response_model=CurrencyInfo)
async def get_currency_rate(currency_code: str, rates_data: dict = Depends(get_all_currencies)):
    """Курс конкретной валюты. RUB - рубль, USD - доллар, EUR - евро и т.д."""
    currency_code = currency_code.upper()
    
    if currency_code not in rates_data["Valute"]:
        raise HTTPException(status_code=404, detail=f"Валюта {currency_code} не найдена")
    
    data = rates_data["Valute"][currency_code]
    
    return data

@currenciesroute.post("/convert", response_model=ConvertResponse)
async def convert_currency(
    request: ConvertRequest, 
    rates_data: dict = Depends(get_all_currencies)  # Зависимость инжектится
):
    """from_currency: USD, amount: 2, to_currency: RUB -> result ≈ 164"""
    from_currency = request.from_currency.upper()
    to_currency = request.to_currency.upper()
    
    # Валидация
    if from_currency not in rates_data["Valute"]:
        raise HTTPException(status_code=404, detail=f"Валюта {from_currency} не найдена")
    if to_currency not in rates_data["Valute"]:
        raise HTTPException(status_code=404, detail=f"Валюта {to_currency} не найдена")
    
    # Получаем курсы
    from_data = rates_data["Valute"][from_currency]
    to_data = rates_data["Valute"][to_currency]
    
    from_value = Decimal(str(from_data["Value"]))
    from_nominal = Decimal(str(from_data["Nominal"]))
    to_value = Decimal(str(to_data["Value"]))
    to_nominal = Decimal(str(to_data["Nominal"]))
    amount = Decimal(str(request.amount))
    from_rate = from_value / from_nominal
    to_rate = to_value / to_nominal
    rate = from_rate / to_rate
    result = amount * rate
    
    return {
        "from_currency": from_currency,
        "to_currency": to_currency,
        "amount": request.amount,
        "result": result,
        "rate": rate
    }   
