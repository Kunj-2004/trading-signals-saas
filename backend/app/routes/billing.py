from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import redis
from datetime import datetime
from typing import Optional

from ..database import SessionLocal
from ..models import User
from ..schemas import CheckoutResponse, BillingStatusResponse, MockPaymentResponse
from ..routes.auth import get_current_user

router = APIRouter(prefix="/billing", tags=["Billing"])

# Redis client for idempotency
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Route 1: POST /billing/create-checkout (MOCK VERSION)
@router.post("/create-checkout", response_model=CheckoutResponse)
async def create_checkout_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mock checkout session for demo purposes
    In production, this would create a real Stripe checkout session
    Price: ₹499
    """
    
    # Check if user is already paid
    if current_user.is_paid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an active subscription"
        )
    
    # Generate a mock session ID
    mock_session_id = f"mock_session_{current_user.id}_{int(datetime.utcnow().timestamp())}"
    
    # In a real app, this would be the Stripe checkout URL
    # For demo, we'll return a mock URL that frontend can handle
    mock_checkout_url = f"http://localhost:3000/mock-payment?session_id={mock_session_id}"
    
    return CheckoutResponse(
        checkout_url=mock_checkout_url,
        session_id=mock_session_id
    )


# Route 2: POST /billing/complete-payment (MOCK PAYMENT)
@router.post("/complete-payment", response_model=MockPaymentResponse)
async def complete_mock_payment(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Complete mock payment - simulates successful Stripe payment
    In production, this would be handled by Stripe webhook
    """
    
    # Check if user is already paid
    if current_user.is_paid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an active subscription"
        )
    
    # Idempotency check using Redis
    idempotency_key = f"payment:mock:{session_id}"
    
    # Check if we've already processed this payment
    if redis_client.exists(idempotency_key):
        return MockPaymentResponse(
            status="already_processed",
            message="This payment has already been processed",
            is_paid=True
        )
    
    # Update user to paid status - Query the user directly from DB
    user = db.query(User).filter(User.id == current_user.id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_paid = True
    db.commit()
    db.refresh(user)  # Refresh after commit
    
    # Set idempotency flag in Redis (expires in 24 hours)
    redis_client.setex(idempotency_key, 86400, "processed")
    
    return MockPaymentResponse(
        status="success",
        message="Payment successful! You now have access to premium signals.",
        is_paid=True
    )


# Route 3: GET /billing/status
@router.get("/status", response_model=BillingStatusResponse)
async def get_billing_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's billing/subscription status
    """
    return BillingStatusResponse(
        is_paid=current_user.is_paid,
        stripe_customer_id=None  # No Stripe in mock version
    )


# Optional: Webhook endpoint (documented but not used in mock)
@router.post("/webhook")
async def stripe_webhook_placeholder():
    """
    Stripe webhook endpoint (placeholder for documentation)
    
    In production, this endpoint would:
    1. Receive webhook events from Stripe
    2. Verify webhook signature
    3. Process checkout.session.completed event
    4. Update user to paid status with idempotency checks
    
    For this demo, payment completion is handled via /billing/complete-payment
    """
    return {
        "note": "This is a placeholder for Stripe webhook integration",
        "production_note": "In production, Stripe would POST to this endpoint when payments complete"
    }