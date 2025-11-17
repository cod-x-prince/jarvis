# C:\JARVIS\jarvis_production\backend\app\main.py

import os
import sys
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.api.router import api_router
from app.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("INFO:     Waiting for application startup.")
    print("INFO:     Application startup complete.")
    yield
    # Shutdown
    print("INFO:     Application shutdown.")

app = FastAPI(lifespan=lifespan)

# Set up CORS
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# --- START OF CHANGES ---

# 1. Define the path to the frontend directory
# This finds the 'frontend' folder, which is two levels up from this file.
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'frontend'))

# 2. Include the API router
# API routes like /api/chat/ask are handled here.
app.include_router(api_router, prefix=settings.API_V1_STR)

# 3. Mount the static frontend files to the root path
# This tells FastAPI to serve index.html, style.css, etc.
# The `html=True` argument makes it serve index.html for the '/' route.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="static")

# --- END OF CHANGES ---