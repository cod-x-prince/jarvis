# backend/app/api/router.py
from fastapi import APIRouter
from .endpoints import chat, system # <-- IMPORT SYSTEM

api_router = APIRouter()
api_router.include_router(chat.router, prefix="/chat")
api_router.include_router(system.router, prefix="/system") # <-- ADD THIS LINE