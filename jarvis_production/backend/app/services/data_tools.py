# backend/app/services/data_tools.py

import os
import json
import asyncio
import google.generativeai as genai
from ..core.config import settings

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data'))

# Define full paths for all data files. This was the missing step.
MEMORY_FILE = os.path.join(DATA_DIR, "memory.json")
USERS_FILE = os.path.join(DATA_DIR, "users.json") # <--- This line was missing
TODO_FILE = os.path.join(DATA_DIR, "todo.json")
WORKFLOWS_FILE = os.path.join(DATA_DIR, "workflows.json")

def run_workflow(name: str):
    """Executes a pre-defined workflow by its name."""
    from .tool_manager import AVAILABLE_TOOLS # Local import to prevent circular dependency
    try:
        with open(settings.WORKFLOWS_FILE, 'r', encoding='utf-8') as f:
            workflows = json.load(f)
        workflow_steps = workflows.get(name.lower())
        if not workflow_steps:
            return f"Sorry, I couldn't find a workflow named '{name}'."

        all_results = []
        for step in workflow_steps:
            tool_name, args = step.get("name"), step.get("args", {})
            tool_function = AVAILABLE_TOOLS.get(tool_name)
            if tool_function:
                result = asyncio.run(tool_function(**args)) if asyncio.iscoroutinefunction(tool_function) else tool_function(**args)
                all_results.append(f"Result from '{tool_name}':\n{result}")
            else:
                all_results.append(f"Warning: Tool '{tool_name}' not found.")
        return "\n\n".join(all_results)
    except Exception as e:
        return f"An error occurred while running the workflow: {e}"

# --- Memory Functions ---
def read_memory():
    """Reads the memory file using the path from settings."""
    if not os.path.exists(settings.MEMORY_FILE):
        return {"user_profile": {}, "key_facts": []}
    try:
        # Added check for empty file
        if os.path.getsize(settings.MEMORY_FILE) > 0:
            with open(settings.MEMORY_FILE, "r", encoding='utf-8') as f:
                return json.load(f)
        return {"user_profile": {}, "key_facts": []}
    except (json.JSONDecodeError, FileNotFoundError):
        return {"user_profile": {}, "key_facts": []}

def write_memory(data):
    """Writes data to the memory file using the path from settings."""
    try:
        # Ensure the data directory exists
        os.makedirs(settings.DATA_DIR, exist_ok=True)
        with open(settings.MEMORY_FILE, "w", encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        # Add a debug print to confirm the write
        print(f"DEBUG: Successfully wrote to {settings.MEMORY_FILE}")
    except Exception as e:
        print(f"ERROR: Failed to write to memory file: {e}")
        
def update_memory(key, value):
    memory = read_memory()
    memory["user_profile"][key] = value
    write_memory(memory)

def get_memory(key: str):
    """Retrieves a specific value from the user's profile in memory."""
    memory = read_memory()
    return memory.get("user_profile", {}).get(key)

# In jarvis_production/backend/app/services/data_tools.py

def get_user_info():
    """Retrieves the AI name, user nickname, and timezone from storage."""
    try:
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, "r") as f:
                users = json.load(f)
                ai_name = users.get("ai_name", "JARVIS")
                # FIX: Changed "nickname" to "user_name" to match what's saved during onboarding.
                nickname = users.get("user_name", "Boss")
                timezone = users.get("timezone", "UTC")
                return ai_name, nickname, timezone
    except Exception:
        pass
    return "JARVIS", "Boss", "UTC" # Default values

def set_briefing_preferences(news_topics: list = None):
    """
    Sets the user's preferences for the proactive daily briefing.

    Args:
        news_topics (list, optional): A list of news topics the user is interested in (e.g., ["AI", "finance"]).
    """
    memory = read_memory()
    if "briefing_preferences" not in memory["user_profile"]:
        memory["user_profile"]["briefing_preferences"] = {}

    if news_topics is not None:
        memory["user_profile"]["briefing_preferences"]["news_topics"] = news_topics
    
    write_memory(memory)
    
    return {"answer": "Your briefing preferences have been updated successfully."}

def add_key_fact(fact: str):
    memory = read_memory()
    if fact not in memory.get("key_facts", []):
        memory.setdefault("key_facts", []).append(fact)
        write_memory(memory)
        return f"OK, I'll remember this: {fact}"
    return "I already have that fact stored in my memory."

# --- To-Do List Functions ---
def read_todo_list():
    if not os.path.exists(settings.TODO_FILE): return []
    try:
        with open(settings.TODO_FILE, "r") as f: return json.load(f)
    except json.JSONDecodeError: return []

def write_todo_list(tasks):
    os.makedirs(os.path.dirname(settings.TODO_FILE), exist_ok=True)
    with open(settings.TODO_FILE, "w") as f: json.dump(tasks, f, indent=4)

# ... all other to-do functions like view_todo_list, add_task_to_list etc.
# can remain as they were, since they use the corrected read/write helpers above.
def view_todo_list():
    """Views the current to-do list."""
    if not os.path.exists(TODO_FILE):
        return {"answer": "Your to-do list is empty."}
    with open(TODO_FILE, 'r') as f:
        tasks = json.load(f)
        # FIX: Return the list under a 'todo_list' key for the frontend
        return {"todo_list": tasks}

def add_task_to_list(task_description: str):
    tasks = read_todo_list()
    new_task = {"id": len(tasks) + 1, "task": task_description, "completed": False}
    tasks.append(new_task)
    write_todo_list(tasks)
    return f"OK, I've added '{task_description}' to your to-do list."

def mark_task_complete(task_id: int):
    tasks = read_todo_list()
    task = next((t for t in tasks if t['id'] == task_id), None)
    if not task: return f"I couldn't find a task with the ID {task_id}."
    task['completed'] = True
    write_todo_list(tasks)
    return f"Great job! I've marked task {task_id} as complete."

def clear_todo_list():
    write_todo_list([])
    return "OK, I've cleared your entire to-do list."

def create_workflow(name: str, steps: list):
    try:
        steps_list = [{'name': step.function_call.name, 'args': dict(step.function_call.args)} for step in steps]
        try:
            with open(settings.WORKFLOWS_FILE, 'r', encoding='utf-8') as f: workflows = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            workflows = {}
        workflows[name.lower()] = steps_list
        os.makedirs(os.path.dirname(settings.WORKFLOWS_FILE), exist_ok=True)
        with open(settings.WORKFLOWS_FILE, 'w', encoding='utf-8') as f: json.dump(workflows, f, indent=4)
        return f"OK, I've created the '{name}' workflow for you."
    except Exception as e:
        return f"Sorry, I ran into an error trying to create that workflow: {e}"
    
# backend/app/services/data_tools.py
import google.generativeai as genai

# ... keep all your other functions ...

def get_natural_greeting():
    """Creates a natural, human-like greeting using the user's profile information."""
    profile = read_memory().get("user_profile", {})
    if not profile.get("user_name"):
        return "Good evening." # Fallback

    # Use the AI to be creative
    model = genai.GenerativeModel('gemini-1.5-flash')
    prompt = f"""
    Create a short, friendly greeting for a user.
    - The current time is evening.
    - The user's name is '{profile.get("user_name")}'.
    - The user's preferred nickname is '{profile.get("nickname")}'.
    - Be welcoming and natural, not robotic.
    - Example: "Good evening, Boss."

    Generate only the greeting sentence.
    """
    response = model.generate_content(prompt)
    return response.text.strip()

def get_user_preferences(user_id: int):
    """Gets the briefing preferences for a specific user."""
    with open(settings.PREFERENCES_PATH, "r") as f:
        preferences_data = json.load(f)
    
    for user_pref in preferences_data:
        if user_pref["user_id"] == user_id:
            return user_pref["preferences"]
    
    # Return default preferences if the user is not found
    return {
        "include_weather": True,
        "include_calendar": True,
        "include_todos": True,
    }