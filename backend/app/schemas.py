from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    is_paid: bool
    created_at: datetime
    stripe_customer_id: Optional[str] = None
    
    class Config:
        from_attributes = True  # For SQLAlchemy models


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


class CheckoutResponse(BaseModel):
    checkout_url: str
    session_id: str


class BillingStatusResponse(BaseModel):
    is_paid: bool
    stripe_customer_id: Optional[str] = None


class MockPaymentResponse(BaseModel):
    status: str
    message: str
    is_paid: bool

class SignalResponse(BaseModel):
    symbol: str
    name: str
    action: str  # BUY, SELL, HOLD
    current_price: float
    target_price: float
    stop_loss: float
    confidence: str  # High, Medium, Low
    timeframe: str  # Intraday, Short Term, Long Term
    timestamp: str
    volume: int
    change_percent: float
    cache_hit: Optional[bool] = None
    limited: Optional[bool] = None
    cached_at: Optional[str] = None
    
    class Config:
        from_attributes = True