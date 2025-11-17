# In jarvis_production/backend/app/services/tool_manager.py

import urllib.parse # <-- Add this import for URL encoding
from .file_tools import list_files_in_workspace, read_file_from_workspace, write_file_to_workspace, move_files_to_trash
from .web_tools import execute_web_search, get_news_headlines, get_weather, show_route_on_map
from .data_tools import (
    view_todo_list,
    add_task_to_list,
    mark_task_complete,
    clear_todo_list,
    run_workflow,
    create_workflow,
    add_key_fact,
    set_briefing_preferences,
)

from .google_tools import (
    get_calendar_events, 
    create_calendar_event, 
    send_email, 
    list_emails,
    read_email,  # <-- use this instead
    get_route_with_instructions
)


# --- REVISED open_app function ---
def open_app(app_name: str, search_query: str = None):
    """
    Opens a known web application like YouTube, Instagram, GitHub, or performs a search within it. 
    Use this tool when a user asks to "open" a specific website.

    Args:
        app_name (str): The name of the application to open (e.g., 'youtube', 'instagram', 'github').
        search_query (str, optional): The search term to use within the application.
    """
    BASE_URLS = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "instagram": "https://www.instagram.com",
        "youttube": "https://www.youtube.com",  # typo tolerance
        "github": "https://github.com",
        "amazon": "https://www.amazon.com",
        "wikipedia": "https://www.wikipedia.org"
    }
    SEARCH_TEMPLATES = {
        "google": "https://www.google.com/search?q=",
        "youtube": "https://www.youtube.com/results?search_query=",
        "youttube": "https://www.youtube.com/results?search_query=",  # typo tolerance
        "github": "https://github.com/search?q=",
        "amazon": "https://www.amazon.com/s?k="
    }

    app_name = app_name.lower()

    if app_name not in BASE_URLS:
        return {"error": f"Sorry, I don't know the address for '{app_name}'."}

    app_name_formatted = app_name.capitalize()

    # Logic for handling a search query
    if search_query and app_name in SEARCH_TEMPLATES:
        encoded_query = urllib.parse.quote_plus(search_query)
        url = f"{SEARCH_TEMPLATES[app_name]}{encoded_query}"
        message = f"Searching {app_name_formatted} for '{search_query}'..."
        # Return both the message and the URL
        return {"answer": message, "open_url": url}
    
    # Logic for just opening the app
    else:
        url = BASE_URLS[app_name]
        message = f"Opening {app_name_formatted}..."
        # Return both the message and the URL
        return {"answer": message, "open_url": url}
    
# This dictionary is the single source of truth for all available tools
AVAILABLE_TOOLS = {
    "get_calendar_events": get_calendar_events,
    "create_calendar_event": create_calendar_event,
    "send_email": send_email,
    "list_emails": list_emails,
    "read_email": read_email,  # <-- updated here
    "list_files_in_workspace": list_files_in_workspace,
    "read_file_from_workspace": read_file_from_workspace,
    "write_file_to_workspace": write_file_to_workspace,
    "move_files_to_trash": move_files_to_trash,
    "execute_web_search": execute_web_search,
    "get_news_headlines": get_news_headlines,
    "get_weather": get_weather,
    "show_route_on_map": show_route_on_map,
    "view_todo_list": view_todo_list,
    "add_task_to_list": add_task_to_list,
    "mark_task_complete": mark_task_complete,
    "clear_todo_list": clear_todo_list,
    "run_workflow": run_workflow,
    "create_workflow": create_workflow,
    "add_key_fact": add_key_fact,
    "open_app": open_app,
    "get_route_with_instructions": get_route_with_instructions,
    "set_briefing_preferences": set_briefing_preferences,
}