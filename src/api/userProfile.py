from fastapi import APIRouter, HTTPException, status, Request, Depends
from src.db.client import MongoDBClient
# from src.schemas.user_schema import UserSchema 
from src.codeDeck.settings import settings
import jwt
from pydantic import BaseModel

router = APIRouter(prefix="/profile", tags=["profile"])

# --- Updated Input Schema ---
class UserProfileUpdate(BaseModel):
    leetcodeUsername: str | None = None
    codingninjasUsername: str | None = None
    githubUsername: str | None = None  # <--- NEW FIELD

# --- Helper to decode JWT from Cookie ---
async def get_current_user_from_token(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
        username = payload.get("username")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# --- Endpoint 1: Add/Update Profile (For the Candidate) ---
@router.post("/update")
async def update_profile(
    profile_data: UserProfileUpdate, 
    username: str = Depends(get_current_user_from_token)
):
    db = MongoDBClient().mongodb
    
    # upsert=True creates it if it doesn't exist, updates if it does
    update_result = await db["user_profiles"].update_one(
        {"username": username}, 
        {"$set": profile_data.model_dump(exclude_none=True)},
        upsert=True
    )
    
    return {"message": "Profile updated successfully", "data": profile_data}

# --- Endpoint 2: Get Profile (For the Recruiter/Dashboard) ---
@router.get("/{target_username}")
async def get_profile(target_username: str):
    db = MongoDBClient().mongodb

    # 1. Check if the user exists in the main 'users' collection
    user_exists = await db["users"].find_one({"username": target_username})
    if not user_exists:
        raise HTTPException(status_code=404, detail="User not found")

    # 2. Fetch the profile data
    profile = await db["user_profiles"].find_one({"username": target_username})
    
    if not profile:
        return {"username": target_username, "profile": "No profile data found"}

    # 3. Return the specific fields required (Updated with Github)
    return {
        "username": target_username,
        "leetcodeUsername": profile.get("leetcodeUsername"),
        "codingninjasUsername": profile.get("codingninjasUsername"),
        "githubUsername": profile.get("githubUsername") # <--- NEW RETURN FIELD
    }