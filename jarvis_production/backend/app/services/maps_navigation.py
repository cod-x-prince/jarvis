# jarvis_production/backend/app/services/maps_navigation.py

import httpx
from ..core.config import settings

BASE_URL = "https://maps.googleapis.com/maps/api/directions/json"

async def get_directions_from_api(origin: str, destination: str):
    """
    Makes a direct call to the Google Maps Directions API.
    """
    if not settings.GOOGLE_MAPS_API_KEY:
        print("ERROR: GOOGLE_MAPS_API_KEY is not set in the .env file.")
        return None

    params = {
        "origin": origin,
        "destination": destination,
        "key": settings.GOOGLE_MAPS_API_KEY,
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"Error calling Google Maps API: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            return None