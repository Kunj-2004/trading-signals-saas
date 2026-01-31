from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from datetime import datetime, timedelta
import redis


from ..database import SessionLocal
from ..models import User
from ..schemas import UserCreate, UserLogin, UserResponse, Token
from ..auth import (
    verify_password, 
    get_password_hash, 
    create_access_token,
    SECRET_KEY,
    ALGORITHM
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Redis client for rate limiting
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

# OAuth2 scheme for JWT
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Rate limiting function
def check_rate_limit(ip: str, max_attempts: int = 5, window: int = 60):
    """
    Check if IP has exceeded rate limit
    max_attempts: Maximum number of attempts
    window: Time window in seconds (default 60 = 1 minute)
    """
    key = f"rate_limit:{ip}"
    current = redis_client.get(key)
    
    if current is None:
        redis_client.setex(key, window, 1)
        return True
    
    if int(current) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many requests. Please try again after {window} seconds"
        )
    
    redis_client.incr(key)
    return True


# Dependency to get current user from JWT token
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    
    return user


# Route 1: POST /auth/signup
@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    user_data: UserCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Create a new user account
    - **email**: Valid email address
    - **password**: Password (min 6 characters recommended)
    """
    # Rate limiting based on IP
    client_ip = request.client.host
    check_rate_limit(client_ip)
    
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Validate email format (basic check)
    if "@" not in user_data.email or "." not in user_data.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email format"
        )
    
    # Validate password length
    if len(user_data.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters long"
        )
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        is_paid=False
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return UserResponse(
        id=new_user.id,
        email=new_user.email,
        is_paid=new_user.is_paid,
        created_at=new_user.created_at
    )


# Route 2: POST /auth/login
@router.post("/login", response_model=Token)
async def login(
    user_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Login with email and password to get JWT token
    - **email**: Registered email
    - **password**: User password
    Returns JWT access token
    """
    # Rate limiting based on IP (stricter for login)
    client_ip = request.client.host
    check_rate_limit(client_ip, max_attempts=5, window=60)
    
    # Find user by email
    user = db.query(User).filter(User.email == user_data.email).first()
    
    # Verify user exists and password is correct
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": user.email})
    
    return Token(
        access_token=access_token,
        token_type="bearer"
    )


# Route 3: GET /auth/me (Protected Route)
@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information
    Requires valid JWT token in Authorization header
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        is_paid=current_user.is_paid,
        created_at=current_user.created_at,
        stripe_customer_id=current_user.stripe_customer_id
    )


# # Optional: Logout endpoint (for clearing client-side token)
# @router.post("/logout")
# async def logout(current_user: User = Depends(get_current_user)):
#     """
#     Logout endpoint (client should delete the token)
#     This is mainly for documentation - JWT logout happens client-side
#     """
#     return {"message": "Successfully logged out. Please delete your access token."}