from pydantic import BaseModel, Field
from typing import Optional, Dict
from datetime import datetime
from decimal import Decimal

class Message(BaseModel):
    message: str 
    
class ConvertResponse(BaseModel):
    from_currency: str
    to_currency: str
    amount: float
    result: Decimal = Field(
        ...,
        json_schema_extra={"example": 82.3742}
    )
    rate: Decimal = Field(
        ...,
        json_schema_extra={"example": 82.0123}
    )

class Credentials(BaseModel):
    username: str
    password: str

class Profile(BaseModel):
    username: str
    age: int
    city: str
    penis_size: float

        
class CurrencyInfo(BaseModel):
    ID: str
    NumCode: str
    CharCode: str
    Nominal: int
    Name: str
    Value: float
    Previous: float

class ConvertRequest(BaseModel):
    from_currency: str = Field(description="Исходная валюта (например, USD, EUR, RUB)")
    amount: float = Field(gt=0, description="Количество для конвертации (больше 0)")
    to_currency: str = Field(description="Целевая валюта (например, USD, EUR, RUB)")

class AllCurrenciesResponse(BaseModel):
    Date: datetime
    Timestamp: datetime
    Valute: dict

