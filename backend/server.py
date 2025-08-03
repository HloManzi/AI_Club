from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime
import bcrypt
import secrets

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Add session middleware with a secure secret key
app.add_middleware(SessionMiddleware, secret_key=secrets.token_hex(32))

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Pydantic Models
class MemberCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str

class MemberLogin(BaseModel):
    username: str
    password: str

class Member(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: str
    full_name: str
    registration_date: datetime = Field(default_factory=datetime.utcnow)

class MemberResponse(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    registration_date: datetime

# Helper functions
def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

async def get_current_user(request: Request) -> Optional[dict]:
    """Get current logged-in user from session"""
    user_id = request.session.get('user_id')
    if not user_id:
        return None
    
    user = await db.members.find_one({"id": user_id})
    return user

# Authentication dependency
async def require_auth(request: Request):
    """Dependency to require authentication"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user

# Routes
@api_router.get("/")
async def root():
    return {"message": "Phoenix Athletics Club API"}

@api_router.post("/register")
async def register_member(member_data: MemberCreate):
    """Register a new member"""
    try:
        # Check if username or email already exists
        existing_user = await db.members.find_one({
            "$or": [
                {"username": member_data.username},
                {"email": member_data.email}
            ]
        })
        
        if existing_user:
            if existing_user['username'] == member_data.username:
                raise HTTPException(status_code=400, detail="Username already taken")
            else:
                raise HTTPException(status_code=400, detail="Email already registered")
        
        # Hash password and create member
        hashed_password = hash_password(member_data.password)
        
        member = Member(
            username=member_data.username,
            email=member_data.email,
            full_name=member_data.full_name
        )
        
        member_doc = member.dict()
        member_doc['hashed_password'] = hashed_password
        
        # Insert member into database
        await db.members.insert_one(member_doc)
        
        return {"message": "Member registered successfully", "member_id": member.id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(status_code=500, detail="Registration failed")

@api_router.post("/login")
async def login_member(login_data: MemberLogin, request: Request):
    """Login a member and create session"""
    try:
        # Find user by username
        user = await db.members.find_one({"username": login_data.username})
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid username or password")
        
        # Verify password
        if not verify_password(login_data.password, user['hashed_password']):
            raise HTTPException(status_code=401, detail="Invalid username or password")
        
        # Create session
        request.session['user_id'] = user['id']
        request.session['username'] = user['username']
        
        # Return user data (without password)
        user_response = MemberResponse(
            id=user['id'],
            username=user['username'],
            email=user['email'],
            full_name=user['full_name'],
            registration_date=user['registration_date']
        )
        
        return {"message": "Login successful", "user": user_response}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(status_code=500, detail="Login failed")

@api_router.get("/profile")
async def get_profile(request: Request, current_user: dict = Depends(require_auth)):
    """Get current user profile"""
    user_response = MemberResponse(
        id=current_user['id'],
        username=current_user['username'],
        email=current_user['email'],
        full_name=current_user['full_name'],
        registration_date=current_user['registration_date']
    )
    return user_response

@api_router.post("/logout")
async def logout_member(request: Request):
    """Logout member and clear session"""
    request.session.clear()
    return {"message": "Logged out successfully"}

@api_router.get("/auth-status")
async def auth_status(request: Request):
    """Check if user is authenticated"""
    user = await get_current_user(request)
    if user:
        user_response = MemberResponse(
            id=user['id'],
            username=user['username'],
            email=user['email'],
            full_name=user['full_name'],
            registration_date=user['registration_date']
        )
        return {"authenticated": True, "user": user_response}
    else:
        return {"authenticated": False, "user": None}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()