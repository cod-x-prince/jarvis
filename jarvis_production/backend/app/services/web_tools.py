# backend/app/services/web_tools.py

import httpx
import datetime
import urllib.parse
from googlesearch import search
from ..core.config import settings
from .data_tools import get_memory

def execute_web_search(query: str):
    """
    (Synchronous) Searches the web for information using Google Search.
    
    Args:
        query (str): The search query.
        
    Returns:
        A formatted string with the top 3 search result URLs.
    """
    try:
        results = list(search(query, num_results=3, lang="en"))
        
        if not results:
            return {"answer": "I couldn't find any information on that topic."}
        
        formatted_results = "Here are the top search results:\n" + "\n".join([f"- {url}" for url in results])
        return {"answer": formatted_results}
        
    except Exception as e:
        if "HTTPError 429" in str(e):
             return {"error": "Google has temporarily blocked search requests due to high volume. Please try again later."}
        return {"error": f"Sorry, an error occurred during web search: {e}"}

async def get_news_headlines(keyword: str = None, category: str = "general", country: str = "us"):
    """
    Gets the latest news headlines. Can be filtered by a keyword, category, and country.

    Args:
        keyword (str, optional): A keyword to search for in the news.
        category (str, optional): The category of news. Defaults to "general".
        country (str, optional): The 2-letter ISO code of the country. Defaults to "us".
    """
    if not settings.NEWS_API_KEY:
        return {"error": "News API key is not configured."}

    # Use the more powerful '/everything' endpoint if a keyword is provided
    if keyword:
        base_url = "https://newsapi.org/v2/everything"
        # URL encode the keyword to handle spaces and special characters
        encoded_keyword = urllib.parse.quote_plus(keyword)
        params = f"q={encoded_keyword}&apiKey={settings.NEWS_API_KEY}"
    else:
        base_url = "https://newsapi.org/v2/top-headlines"
        params = f"country={country}&category={category}&apiKey={settings.NEWS_API_KEY}"
        
    url = f"{base_url}?{params}"
           
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            news_data = response.json()
        
        articles = news_data.get('articles', [])
        if not articles:
            return {"answer": "I couldn't find any recent headlines for that query."}
            
        headlines = [f"- {article['title']}" for article in articles[:5]]
        return {"answer": "\n".join(headlines)}

    except httpx.HTTPStatusError as http_err:
        return {"error": f"Failed to retrieve news. A web error occurred: {http_err}"}
    except Exception as e:
        return {"error": f"An unexpected error occurred while fetching news: {e}"}
    
async def get_weather(location: str = None, lat: float = None, lon: float = None):
    """Fetches comprehensive weather data using the free, no-key-required Open-Meteo API."""
    city_name = location or "Current Location"

    if location and (lat is None or lon is None):
        try:
            async with httpx.AsyncClient() as client:
                geocode_url = f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1&language=en&format=json"
                response = await client.get(geocode_url)
                response.raise_for_status()
                location_data = response.json()
                if location_data.get("results"):
                    lat = location_data["results"][0]["latitude"]
                    lon = location_data["results"][0]["longitude"]
                    city_name = location_data["results"][0]["name"]
                else:
                    return {"error": "Location not found."}
        except Exception as e:
            return {"error": f"Could not get coordinates for location: {e}"}

    if lat is not None and lon is not None:
        try:
            async with httpx.AsyncClient() as client:
                params = {
                    "latitude": lat, "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,rain,pressure_msl,surface_pressure,wind_speed_10m,dew_point_2m,uv_index",
                    "daily": "temperature_2m_max,temperature_2m_min,sunrise,sunset",
                    "wind_speed_unit": "ms", "timezone": "auto"
                }
                weather_url = "https://api.open-meteo.com/v1/forecast"
                response = await client.get(weather_url, params=params)
                response.raise_for_status()
                data = response.json()

                current = data['current']
                daily = data['daily']
                return {
                    "name": city_name, "temp": current['temperature_2m'],
                    "temp_min": daily['temperature_2m_min'][0], "temp_max": daily['temperature_2m_max'][0],
                    "feels_like": current['apparent_temperature'],
                    "pressure": current.get('surface_pressure') or current.get('pressure_msl'),
                    "humidity": current['relative_humidity_2m'], "dew_point": current['dew_point_2m'],
                    "visibility": 10000, "wind_speed": current['wind_speed_10m'],
                    "sunrise": int(datetime.datetime.fromisoformat(daily['sunrise'][0]).timestamp()),
                    "sunset": int(datetime.datetime.fromisoformat(daily['sunset'][0]).timestamp()),
                    "uvi": current['uv_index'], "description": "Clear Sky", "icon": "01d",
                    "rain_1h": current.get('rain', 0), "aqi": 1
                }
        except Exception as e:
            return {"error": f"An unexpected error occurred while fetching weather: {e}"}

    return {"error": "A location or coordinates must be provided."}

def show_route_on_map(end_location: str, start_location: str = None):
    """
    Finds and displays a route on Google Maps between two locations. 
    Use this tool whenever a user asks for directions, a route, or how to get from one place to another.

    Args:
        end_location (str): The destination of the journey (e.g., "Kolkata").
        start_location (str, optional): The starting point of the journey (e.g., "Delhi"). 
                                        If omitted, uses the user's last known location.
    """
    if not start_location:
        lat = get_memory("last_known_lat")
        lon = get_memory("last_known_lon")
        if lat and lon:
            start_location = f"{lat},{lon}"
        else:
            return {"error": "I don't know your current location. Please tell me where you're starting from."}

    if not settings.GOOGLE_MAPS_API_KEY:
        return {"error": "The Google Maps API key is not configured."}

    base_url = "https://www.google.com/maps/embed/v1/directions"
    
    encoded_start = urllib.parse.quote_plus(start_location)
    encoded_end = urllib.parse.quote_plus(end_location)

    map_url = (
        f"{base_url}"
        f"?key={settings.GOOGLE_MAPS_API_KEY}"
        f"&origin={encoded_start}"
        f"&destination={encoded_end}"
    )

    return {
        "answer": f"Of course. Here is the route from {start_location.split(',')[0] if ',' in start_location else start_location} to {end_location}.",
        "map_url": map_url
    }