# backend/app/api/endpoints/system.py
from fastapi import APIRouter
from pydantic import BaseModel

from ...services.data_tools import get_user_info, update_memory, read_memory

router = APIRouter()

class OnboardingRequest(BaseModel):
    answer: str
    step: int

@router.get("/status", tags=["System"])
def check_status():
    """Checks if the initial user setup has been completed."""
    profile = read_memory().get("user_profile", {})
    if not profile or "user_name" not in profile:
        return {"setup_complete": False}
    ai_name, user_name, _ = get_user_info()
    return {"setup_complete": True, "user_name": user_name, "ai_name": ai_name}

@router.post("/onboarding_step", tags=["System"])
def handle_onboarding(request: OnboardingRequest):
    """Handles the multi-step user and AI setup process."""
    if request.step == 1: # User names the AI
        update_memory("ai_name", request.answer)
    elif request.step == 2: # User provides their name
        update_memory("user_name", request.answer)
        update_memory("nickname", request.answer) # Default nickname to user's name

    return {"status": "success", "step": request.step}