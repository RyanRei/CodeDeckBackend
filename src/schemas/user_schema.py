from pydantic import BaseModel, Field
from src.utils.validator import PyObjectId
from typing import Optional

class UserSchema(BaseModel):
    id: PyObjectId = Field(default=None, alias="_id")
    username: str
    password_hash: str
    role: str = "student"

    class Config:
        populate_by_name = True

class UserProfileSchema(BaseModel):
    leetcodeUsername: Optional[str] = None
    codingninjasUsername: Optional[str] = None
    githubUsername: Optional[str] = None  # <--- NEW FIELD

    class Config:
        populate_by_name = True