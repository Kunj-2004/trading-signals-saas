from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import redis
import json
import random
from datetime import datetime
from typing import List

from ..database import SessionLocal
from ..models import User
from ..schemas import SignalResponse
from ..routes.auth import get_current_user

router = APIRouter(prefix="/signals", tags=["Signals"])

# Redis client for caching
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Cache TTL (Time To Live) - 5 minutes
CACHE_TTL = 300  # 5 minutes in seconds

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def generate_mock_signals() -> List[dict]:
    """
    Generate mock trading signals
    Simulates signals from Zerodha or any trading platform
    """
    stocks = [
        {'symbol': 'NIFTY50', 'name': 'Nifty 50 Index'},
        {'symbol': 'BANKNIFTY', 'name': 'Bank Nifty Index'},
        {'symbol': 'RELIANCE', 'name': 'Reliance Industries'},
        {'symbol': 'TCS', 'name': 'Tata Consultancy Services'},
        {'symbol': 'INFY', 'name': 'Infosys'},
        {'symbol': 'HDFCBANK', 'name': 'HDFC Bank'},
        {'symbol': 'ICICIBANK', 'name': 'ICICI Bank'},
        {'symbol': 'SBIN', 'name': 'State Bank of India'},
        {'symbol': 'BHARTIARTL', 'name': 'Bharti Airtel'},
        {'symbol': 'ITC', 'name': 'ITC Limited'}
    ]
    
    signals = []
    current_time = datetime.utcnow()
    
    for stock in stocks:
        action = random.choice(['BUY', 'SELL', 'HOLD'])
        base_price = random.randint(500, 5000)
        
        # Generate more detailed signal
        signal = {
            'symbol': stock['symbol'],
            'name': stock['name'],
            'action': action,
            'current_price': round(base_price + random.uniform(-50, 50), 2),
            'target_price': round(base_price + random.uniform(10, 100), 2) if action == 'BUY' else round(base_price - random.uniform(10, 100), 2),
            'stop_loss': round(base_price - random.uniform(20, 80), 2) if action == 'BUY' else round(base_price + random.uniform(20, 80), 2),
            'confidence': random.choice(['High', 'Medium', 'Low']),
            'timeframe': random.choice(['Intraday', 'Short Term', 'Long Term']),
            'timestamp': current_time.isoformat(),
            'volume': random.randint(100000, 10000000),
            'change_percent': round(random.uniform(-5, 5), 2)
        }
        
        signals.append(signal)
    
    return signals


def cache_signals(signals: List[dict]):
    """
    Cache signals in Redis with TTL
    """
    try:
        redis_client.setex(
            'signals:latest',
            CACHE_TTL,
            json.dumps(signals)
        )
        # Also store timestamp of when cache was created
        redis_client.setex(
            'signals:timestamp',
            CACHE_TTL,
            datetime.utcnow().isoformat()
        )
    except Exception as e:
        print(f"Error caching signals: {e}")


def get_cached_signals() -> List[dict] | None:
    """
    Retrieve cached signals from Redis
    Returns None if cache is empty or expired
    """
    try:
        cached_data = redis_client.get('signals:latest')
        if cached_data:
            return json.loads(cached_data)
        return None
    except Exception as e:
        print(f"Error retrieving cached signals: {e}")
        return None


def get_cache_timestamp() -> str | None:
    """
    Get timestamp of when cache was created
    """
    try:
        return redis_client.get('signals:timestamp')
    except Exception as e:
        print(f"Error retrieving cache timestamp: {e}")
        return None


# Route 1: GET /signals (Main endpoint)
@router.get("/", response_model=List[SignalResponse])
async def get_signals(
    paid: bool = None,  # Optional query parameter for filtering
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get trading signals
    
    - **Free users**: See limited signals (first 3)
    - **Paid users**: See all signals
    - Signals are cached for 5 minutes for performance
    """
    
    # Try to get signals from cache first
    signals = get_cached_signals()
    cache_hit = True
    
    # If cache is empty or expired, generate new signals
    if signals is None:
        signals = generate_mock_signals()
        cache_signals(signals)
        cache_hit = False
    
    # Filter signals based on user subscription
    if not current_user.is_paid:
        # Free users see only first 3 signals
        print(f"DEBUG AFTER REFRESH: User is_paid: {current_user.is_paid}") #debug
        filtered_signals = signals[:3 ]
        limited = True
    else:
        # Paid users see all signals
        print(f"DEBUG AFTER REFRESH: User is_paid: {current_user.is_paid}") #debug
        filtered_signals = signals
        limited = False
    
    # Add metadata to response
    cache_timestamp = get_cache_timestamp()
    
    # Convert to response format with metadata
    response_signals = []
    for signal in filtered_signals:
        signal_copy = signal.copy()
        signal_copy['cache_hit'] = cache_hit
        signal_copy['limited'] = limited
        if cache_timestamp:
            signal_copy['cached_at'] = cache_timestamp
        response_signals.append(signal_copy)
    
    return response_signals


# Route 2: POST /signals/refresh (Force refresh cache)
@router.post("/refresh")
async def refresh_signals(
    current_user: User = Depends(get_current_user)
):
    """
    Force refresh the signals cache
    Generates new signals and updates cache
    Only available to authenticated users
    """
    
    # Generate new signals
    new_signals = generate_mock_signals()
    
    # Update cache
    cache_signals(new_signals)
    
    return {
        "status": "success",
        "message": "Signals cache refreshed successfully",
        "signal_count": len(new_signals),
        "cached_at": datetime.utcnow().isoformat(),
        "ttl_seconds": CACHE_TTL
    }


# Route 3: GET /signals/stats (Signal statistics)
@router.get("/stats")
async def get_signal_stats(
    current_user: User = Depends(get_current_user)
):
    """
    Get statistics about available signals and cache status
    """
    
    signals = get_cached_signals()
    cache_timestamp = get_cache_timestamp()
    
    if signals is None:
        signals = generate_mock_signals()
        cache_signals(signals)
        cache_status = "miss"
    else:
        cache_status = "hit"
    
    # Calculate statistics
    buy_signals = len([s for s in signals if s['action'] == 'BUY'])
    sell_signals = len([s for s in signals if s['action'] == 'SELL'])
    hold_signals = len([s for s in signals if s['action'] == 'HOLD'])
    
    return {
        "total_signals": len(signals),
        "buy_signals": buy_signals,
        "sell_signals": sell_signals,
        "hold_signals": hold_signals,
        "user_access": "full" if current_user.is_paid else "limited",
        "visible_signals": len(signals) if current_user.is_paid else 3,
        "cache_status": cache_status,
        "cached_at": cache_timestamp,
        "cache_ttl_seconds": CACHE_TTL,
        "is_paid_user": current_user.is_paid
    }


# Route 4: GET /signals/{symbol} (Get specific signal by symbol)
@router.get("/{symbol}", response_model=SignalResponse)
async def get_signal_by_symbol(
    symbol: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific signal by stock symbol
    Requires paid subscription to access
    """
    
    # Only paid users can access specific signals
    if not current_user.is_paid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This feature is only available for paid subscribers. Please upgrade your account."
        )
    
    # Get signals from cache or generate new ones
    signals = get_cached_signals()
    if signals is None:
        signals = generate_mock_signals()
        cache_signals(signals)
    
    # Find signal by symbol (case-insensitive)
    symbol_upper = symbol.upper()
    signal = next((s for s in signals if s['symbol'] == symbol_upper), None)
    
    if signal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Signal for symbol '{symbol}' not found"
        )
    
    return signal


# Optional: Clear cache endpoint (useful for testing)
@router.delete("/cache/clear")
async def clear_cache(
    current_user: User = Depends(get_current_user)
):
    """
    Clear the signals cache
    Useful for testing and development
    """
    
    try:
        redis_client.delete('signals:latest')
        redis_client.delete('signals:timestamp')
        return {
            "status": "success",
            "message": "Signals cache cleared successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error clearing cache: {str(e)}"
        )