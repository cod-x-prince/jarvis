# In jarvis_production/backend/app/api/endpoints/chat.py

import json
import traceback
import inspect
import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions
import litellm

from ...schemas.chat import AskRequest, BriefingRequest
from ...services.tool_manager import AVAILABLE_TOOLS
from ...core.config import settings
from app.jarvis_brain import get_ai_response
from app.state_manager import conversation_history

# --- CORRECTED IMPORTS ---
from ...services.data_tools import (
    update_memory,
    get_user_info,
    get_user_preferences,
    view_todo_list  # This is the only import needed for the to-do list
)
# -------------------------

from ...services.web_tools import get_weather
from ...services.google_tools import get_calendar_events

router = APIRouter()

try:
    genai.configure(api_key=settings.GOOGLE_API_KEY)
except Exception as e:
    print(f"Error configuring Generative AI: {e}")

@router.post("/briefing", tags=["Chat"])
async def get_briefing(request: BriefingRequest):
    """Provides a personalized morning briefing based on user preferences."""
    conversation_history.clear()

    update_memory("last_known_lat", request.lat)
    update_memory("last_known_lon", request.lon)

    ai_name, nickname, timezone = get_user_info()
    user_preferences = get_user_preferences(1)

    now = datetime.datetime.now()
    greeting = f"Good evening, {nickname}."
    if 5 <= now.hour < 12:
        greeting = f"Good morning, {nickname}."
    elif 12 <= now.hour < 18:
        greeting = f"Good afternoon, {nickname}."

    date_str = f"Today is {now.strftime('%A, %B %d, %Y')}."

    briefing_components = {
        "greeting": greeting,
        "date_str": date_str,
    }

    if user_preferences.get("include_weather"):
        briefing_components["weather_data"] = await get_weather(lat=request.lat, lon=request.lon)

    if user_preferences.get("include_calendar"):
        briefing_components["calendar_events"] = get_calendar_events()

    if user_preferences.get("include_todos"):
        # This correctly uses the imported function
        todo_data = view_todo_list()
        # And safely gets the list from the returned dictionary
        briefing_components["todo_list"] = todo_data.get("todo_list", [])

    return briefing_components


@router.post("/ask", tags=["Chat"])
async def handle_ask(request: AskRequest):
    """Handles user questions by calling the core AI brain and returning a standard JSON response."""
    try:
        response_data = await get_ai_response(request.question)
        return response_data

    except (google_exceptions.ResourceExhausted, google_exceptions.PermissionDenied) as e:
        print(f"Primary model failed: {e}. Switching to fallback model (Ollama)...")

        messages = [
            {"role": entry['role'], "content": entry['parts'][0]}
            for entry in conversation_history
            if not (entry['role'] == 'model' and not entry['parts'][0])
        ]

        try:
            response = await litellm.acompletion(
                model=f"ollama/{'llama3:8b-instruct-q4_K_M'}",
                messages=messages,
                api_base="http://localhost:11434",
                stream=False
            )

            fallback_answer = response.choices[0].message.content
            final_answer = (
                "*Switched to local model due to API limits. Tool usage is disabled.*\n\n"
                f"{fallback_answer}"
            )

            conversation_history.append({'role': 'model', 'parts': [final_answer]})

            return {"answer": final_answer}

        except Exception as ollama_error:
            print(f"Ollama fallback also failed: {ollama_error}")
            raise HTTPException(status_code=500, detail="Both primary and fallback models are unavailable.")

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))