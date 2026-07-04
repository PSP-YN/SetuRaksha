"""
Authentication Router
======================
User registration, login, and token management.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field, validator
from typing import Optional
import re
from passlib.context import CryptContext
from auth.jwt_handler import create_access_token, decode_access_token
from utils.logger import logger, log_audit

router = APIRouter()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Models
class UserRegister(BaseModel):
    email: str = Field(..., regex=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    password: str = Field(..., min_length=8, max_length=100)
    name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., regex=r'^\+?[1-9]\d{9,14}$')

    @validator('password')
    def password_strength(cls, v):
        """Validate password strength."""
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        return v

class UserLogin(BaseModel):
    email: str = Field(..., regex=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    password: str = Field(..., min_length=1)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

# In-memory user storage (replace with Neo4j in production)
USERS_DB = {}

def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return pwd_context.verify(plain_password, hashed_password)

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegister):
    """Register a new user."""
    # Check if user already exists
    if user_data.email in USERS_DB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    # Hash password
    hashed_password = hash_password(user_data.password)
    
    # Store user (in production, store in Neo4j)
    user_id = f"user_{len(USERS_DB) + 1}"
    USERS_DB[user_data.email] = {
        "id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "phone": user_data.phone,
        "hashed_password": hashed_password,
        "role": "user"
    }
    
    # Create access token
    token_data = {
        "sub": user_id,
        "email": user_data.email,
        "role": "user"
    }
    access_token = create_access_token(token_data)
    
    # Log audit event
    log_audit(user_id, "USER_REGISTER", "user_account", {"email": user_data.email})
    
    logger.info(f"New user registered: {user_data.email}")
    
    return TokenResponse(
        access_token=access_token,
        user={
            "id": user_id,
            "email": user_data.email,
            "name": user_data.name,
            "role": "user"
        }
    )

@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    """Authenticate user and return access token."""
    # Find user
    user = USERS_DB.get(credentials.email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(credentials.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Create access token
    token_data = {
        "sub": user["id"],
        "email": user["email"],
        "role": user["role"]
    }
    access_token = create_access_token(token_data)
    
    # Log audit event
    log_audit(user["id"], "USER_LOGIN", "user_account", {"email": credentials.email})
    
    logger.info(f"User logged in: {credentials.email}")
    
    return TokenResponse(
        access_token=access_token,
        user={
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "role": user["role"]
        }
    )

@router.post("/verify")
async def verify_token(token: str):
    """Verify JWT token and return user info."""
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        
        if user_id:
            # Find user by ID
            user = next((u for u in USERS_DB.values() if u["id"] == user_id), None)
            if user:
                return {
                    "valid": True,
                    "user": {
                        "id": user["id"],
                        "email": user["email"],
                        "name": user["name"],
                        "role": user["role"]
                    }
                }
        
        return {"valid": False}
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        return {"valid": False}
