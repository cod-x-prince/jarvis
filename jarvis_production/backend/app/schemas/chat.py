# backend/app/schemas/chat.py
from pydantic import BaseModel

class AskRequest(BaseModel):
    question: str

class BriefingRequest(BaseModel): # <-- ADD THIS
    lat: float
    lon: float