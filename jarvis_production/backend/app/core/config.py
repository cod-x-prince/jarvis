# backend/app/core/config.py
import os
from functools import lru_cache
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
from typing import List # <-- Import List

# --- CORRECTED PATH LOGIC ---
# This correctly calculates the path to the 'backend' directory and the project root
APP_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__))) # This is the /app directory
BACKEND_DIR = os.path.dirname(APP_DIR) # This is the /backend directory
PROJECT_ROOT = os.path.dirname(BACKEND_DIR) # This is the /jarvis_production directory

# This now points to the correct location: /backend/.env
dotenv_path = os.path.join(BACKEND_DIR, '.env')
load_dotenv(dotenv_path=dotenv_path)
# --- END CORRECTION ---

class Settings(BaseSettings):
    # API Keys will now be loaded correctly from the .env file
    GOOGLE_API_KEY: str | None = None
    NEWS_API_KEY: str | None = None
    OPENWEATHER_API_KEY: str | None = None
    GOOGLE_MAPS_API_KEY: str | None = None
    PORCUPINE_ACCESS_KEY: str | None = None 

    # --- START OF NEW SETTINGS ---
    API_V1_STR: str = "/api"
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ]
    # --- END OF NEW SETTINGS ---

    # --- CORRECTED: All path variables are now part of the Settings model ---
    PROJECT_ROOT: str = PROJECT_ROOT
    BACKEND_DIR: str = BACKEND_DIR
    
    DATA_DIR: str = os.path.join(PROJECT_ROOT, 'data')
    TODO_FILE: str = os.path.join(DATA_DIR, 'todo.json')
    CREDENTIALS_PATH: str = os.path.join(DATA_DIR, 'credentials.json')
    MEMORY_FILE: str = os.path.join(DATA_DIR, 'memory.json')
    WORKFLOWS_FILE: str = os.path.join(DATA_DIR, 'workflows.json')
    TOKEN_PATH: str = os.path.join(DATA_DIR, 'token.json')
    PREFERENCES_PATH: str = os.path.join(DATA_DIR, "preferences.json")
    WORKSPACE_DIR: str = os.path.join(PROJECT_ROOT, 'workspace') # This was the missing attribute

    SCOPES: list[str] = [
        "https://www.googleapis.com/auth/calendar", 
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.readonly"
    ]

@lru_cache
def get_settings():
    return Settings()

settings = get_settings()
# --- END CORRECTION ---