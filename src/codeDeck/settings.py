from pydantic_settings import BaseSettings

class AppSettings(BaseSettings):
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        # Note: Your env variables in .env must start with "app_" 
        # e.g., app_GEMINI_API_KEY=...
        env_prefix = "app_"
        
    MONGO_DB_URL: str
    MONGO_DB_NAME: str
    JWT_SECRET_KEY: str
    
    # Judge0 Settings (Existing)
    JUDGE0_URL: str
    JUDGE0_API_KEY: str
    JUDGE0_RAPIDAPI_HOST: str

    # --- NEW: AI Settings ---
    GEMINI_API_KEY: str

settings = AppSettings()