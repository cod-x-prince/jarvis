# In jarvis_production/backend/app/services/google_tools.py
import datetime
import os.path
import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from ..core.config import settings
from ..services import maps_navigation
import re
from .data_tools import update_memory, get_memory, read_memory

async def get_route_with_instructions(origin: str, destination: str):
    """
    Gets a map URL, distance, duration, and turn-by-turn directions for a route.
    """
    try:
        directions_data = await maps_navigation.get_directions_from_api(origin, destination)

        if not directions_data or "routes" not in directions_data or not directions_data["routes"]:
            return {"answer": "I'm sorry, I couldn't find a route for that request."}

        route = directions_data["routes"][0]
        leg = route["legs"][0]

        distance = leg["distance"]["text"]
        duration = leg["duration"]["text"]
        
        # Extract the turn-by-turn steps from the API response
        steps = [step["html_instructions"].replace("<b>", "").replace("</b>", "") for step in leg["steps"]]
        
        # Construct the Google Maps URL
        map_url = f"https://www.google.com/maps/dir/?api=1&origin={origin.replace(' ', '+')}&destination={destination.replace(' ', '+')}"

        return {
            "map_url": map_url,
            "answer": f"I've found a route for you. It's about {distance} and should take around {duration}.",
            "steps": steps,
            "prompt": "Should we start the journey?"
        }
    except Exception as e:
        print(f"Error in get_route_with_instructions: {e}")
        return {"answer": "I had trouble getting the route details."}

def _get_credentials():
    """Gets valid user credentials from storage or initiates the authentication flow."""
    creds = None
    if os.path.exists(settings.TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(settings.TOKEN_PATH, settings.SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(settings.CREDENTIALS_PATH):
                print(f"FATAL ERROR: credentials.json not found at {settings.CREDENTIALS_PATH}")
                print("Please follow the Google Cloud setup instructions to get this file.")
                return None
            flow = InstalledAppFlow.from_client_secrets_file(
                settings.CREDENTIALS_PATH, settings.SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open(settings.TOKEN_PATH, "w") as token:
            token.write(creds.to_json())
    return creds

def create_calendar_event(summary: str, start_time: str, end_time: str, location: str = None, description: str = None):
    """Creates a new event on the user's Google Calendar."""
    creds = _get_credentials()
    if not creds:
        return {"error": "Authentication failed. Could not get Google credentials."}
    try:
        service = build("calendar", "v3", credentials=creds)
        event = {
            "summary": summary,
            "location": location,
            "description": description,
            "start": {
                "dateTime": start_time,
                "timeZone": "UTC", # Or your local timezone
            },
            "end": {
                "dateTime": end_time,
                "timeZone": "UTC", # Or your local timezone
            },
        }
        created_event = service.events().insert(calendarId="primary", body=event).execute()
        return {"answer": f"Event created successfully: {created_event.get('htmlLink')}"}
    except Exception as e:
        return {"error": f"An error occurred creating the calendar event: {e}"}
# --- END NEW FUNCTION ---

def list_emails(query: str = "is:unread", max_results: int = 5):
    """
    Step 1 of a two-step process to find and read emails.
    Searches for emails and lists their subjects. If no query is provided, it lists the latest unread emails.
    This tool should be used first to find emails.

    Args:
        query (str, optional): The search term or query (e.g., "from:elonmusk", "project update"). Defaults to "is:unread".
        max_results (int): The maximum number of emails to list.
    """
    creds = _get_credentials()
    if not creds: return {"error": "Authentication failed."}
    
    try:
        service = build("gmail", "v1", credentials=creds)
        results = service.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
        messages = results.get("messages", [])

        if not messages:
            return {"answer": f"I couldn't find any emails matching your query: '{query}'."}

        email_previews = []
        email_objs = []
        for msg in messages:
            msg_data = service.users().messages().get(userId="me", id=msg['id'], format='metadata', metadataHeaders=['Subject']).execute()
            subject = next((h["value"] for h in msg_data["payload"]["headers"] if h["name"].lower() == "subject"), "No Subject")
            email_previews.append(subject)
            email_objs.append({'id': msg['id'], 'subject': subject})
        
        # Save the message IDs to memory for the next step
        update_memory('last_email_search_results', email_objs)

        # Format the response as a numbered markdown list
        formatted_list = "\n".join([f"{i+1}. {subject}" for i, subject in enumerate(email_previews)])
        return {"answer": f"I found {len(email_previews)} emails:\n{formatted_list}"}

    except Exception as e:
        return {"error": f"An error occurred while listing emails: {e}"}

def read_email(selection: float):
    """
    Reads the content of a specific email from the last search results.
    The 'selection' is the 1-based index of the email to read.
    """
    try:
        # --- THIS IS THE FIX ---
        # Convert the incoming selection (which might be a float like 1.0) to an integer.
        # We subtract 1 because AI's count from 1, but Python lists count from 0.
        email_index = int(selection) - 1
        # --- END OF FIX ---

        # Read the stored email list from memory
        full_memory = read_memory()
        email_list = full_memory.get("last_email_search_results", [])

        if not email_list or not (0 <= email_index < len(email_list)):
            return {"answer": "That selection is invalid. Please try searching for emails again."}

        selected_email_id = email_list[email_index]['id']
        
        creds = _get_credentials()
        if not creds:
            return {"error": "Authentication failed."}
        service = build('gmail', 'v1', credentials=creds)
        
        # Get the full email details using its ID
        message = service.users().messages().get(userId='me', id=selected_email_id, format='full').execute()
        payload = message.get('payload', {})
        
        snippet = message.get('snippet', 'No snippet available.')
        
        body = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data')
                    if data:
                        body = base64.urlsafe_b64decode(data).decode()
                        break
        
        return {"answer": f"Subject: {email_list[email_index]['subject']}\n\nSnippet: {snippet}\n\nBody: {body}"}

    except Exception as e:
        print(f"An error occurred while reading the email: {e}")
        return {"answer": f"An error occurred while reading the email: {e}"}

def get_calendar_events():
    """Gets upcoming events from the user's primary Google Calendar within the next year."""
    try:
        creds = _get_credentials()
        if not creds:
            return {"error": "Authentication failed."}
        service = build("calendar", "v3", credentials=creds)
        
        now = datetime.datetime.utcnow()
        time_min = now.isoformat() + "Z"
        time_max = (now + datetime.timedelta(days=365)).isoformat() + "Z"

        events_result = service.events().list(
            calendarId="primary", 
            timeMin=time_min,
            timeMax=time_max,
            maxResults=10, 
            singleEvents=True, 
            orderBy="startTime"
        ).execute()
        events = events_result.get("items", [])
        
        if not events:
            return {"answer": "You have no upcoming events in the next year."}
            
        formatted_events = []
        for event in events:
            start = event["start"].get("dateTime", event["start"].get("date"))
            formatted_events.append({"start": start, "summary": event["summary"]})
            
        return {"calendar_events": formatted_events}

    except Exception as e:
        return {"error": f"An error occurred with Google Calendar: {e}"}

def send_email(to: str, subject: str, body: str):
    """Sends an email to a specified recipient."""
    creds = _get_credentials()
    if not creds:
        return {"error": "Authentication failed. Could not get Google credentials."}
    try:
        service = build("gmail", "v1", credentials=creds)
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        create_message = {"raw": raw_message}
        service.users().messages().send(userId="me", body=create_message).execute()
        return {"answer": "Email sent successfully."}
    except Exception as e:
        return {"error": f"An error occurred sending the email: {e}"}

# This part allows the script to be run directly for the initial authentication
if __name__ == "__main__":
    print("Attempting to authenticate with Google to create token.json...")
    creds = _get_credentials()
    if creds:
        print("\nAuthentication successful! token.json has been created in your 'data' directory.")
        print("You can now restart your main JARVIS application server.")
    else:
        print("\nAuthentication failed. Please ensure your 'credentials.json' is correctly placed in the 'data' directory and try again.")