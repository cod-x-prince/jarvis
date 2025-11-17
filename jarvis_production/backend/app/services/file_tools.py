# backend/app/services/file_tools.py

import os
import datetime
import json
from ..core.config import settings

TRASH_MANIFEST_PATH = os.path.join(settings.WORKSPACE_DIR, '.trash', 'trash_manifest.json')

def _read_trash_manifest():
    """Helper function to read the trash manifest."""
    if not os.path.exists(TRASH_MANIFEST_PATH):
        return {}
    try:
        if os.path.getsize(TRASH_MANIFEST_PATH) == 0:
            return {}
        with open(TRASH_MANIFEST_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}

def _write_trash_manifest(data):
    """Helper function to write to the trash manifest."""
    os.makedirs(os.path.dirname(TRASH_MANIFEST_PATH), exist_ok=True)
    with open(TRASH_MANIFEST_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)

def cleanup_old_trash_files():
    """Deletes files from the trash that are older than 30 days."""
    manifest = _read_trash_manifest()
    files_to_keep = {}
    thirty_days_ago = datetime.datetime.now() - datetime.timedelta(days=30)
    
    for filename, deleted_at_str in manifest.items():
        deleted_at = datetime.datetime.fromisoformat(deleted_at_str)
        if deleted_at > thirty_days_ago:
            files_to_keep[filename] = deleted_at_str
        else:
            try:
                file_path = os.path.join(settings.WORKSPACE_DIR, '.trash', filename)
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f"Error deleting old trash file {filename}: {e}")
    
    _write_trash_manifest(files_to_keep)

def move_files_to_trash(filenames: list[str]):
    """Moves one or more files from the workspace to the trash folder."""
    cleanup_old_trash_files()
    moved_files, errors = [], []
    for filename in filenames:
        if ".." in filename or "/" in filename or "\\" in filename:
            errors.append(f"Invalid filename skipped: {filename}")
            continue
        
        source_path = os.path.join(settings.WORKSPACE_DIR, filename)
        trash_path = os.path.join(settings.WORKSPACE_DIR, '.trash', filename)

        if not os.path.exists(source_path):
            errors.append(f"File not found: {filename}")
            continue
        try:
            os.rename(source_path, trash_path)
            manifest = _read_trash_manifest()
            manifest[filename] = datetime.datetime.now().isoformat()
            _write_trash_manifest(manifest)
            moved_files.append(filename)
        except Exception as e:
            errors.append(f"Could not move {filename}: {e}")
            
    summary = ""
    if moved_files:
        summary += f"Successfully moved {', '.join(moved_files)} to the trash. "
    if errors:
        summary += f"Encountered errors with: {', '.join(errors)}."
    
    return summary or "No valid files were specified to move."

def list_files_in_workspace():
    """Lists all the files and directories currently in the workspace folder."""
    cleanup_old_trash_files()
    if not os.path.exists(settings.WORKSPACE_DIR):
        return "The workspace directory doesn't exist."
    
    files = [f for f in os.listdir(settings.WORKSPACE_DIR) if f != '.trash']
    if not files:
        return "The workspace is currently empty."
    
    return "Files in workspace:\n- " + "\n- ".join(files)

def read_file_from_workspace(filename: str):
    """Reads the content of a specific file from the workspace folder."""
    if ".." in filename or "/" in filename or "\\" in filename:
        return "Error: Invalid filename. Only files directly in the workspace can be accessed."
    file_path = os.path.join(settings.WORKSPACE_DIR, filename)
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f"Content of '{filename}':\n\n{f.read()}"
    except FileNotFoundError:
        return f"Error: The file '{filename}' was not found in the workspace."
    except Exception as e:
        return f"An error occurred while reading the file: {e}"

def write_file_to_workspace(filename: str, content: str):
    """Writes or overwrites a file in the workspace folder with the given content."""
    if ".." in filename or "/" in filename or "\\" in filename:
        return "Error: Invalid filename. Only files directly in the workspace can be written to."
    file_path = os.path.join(settings.WORKSPACE_DIR, filename)
    try:
        os.makedirs(settings.WORKSPACE_DIR, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Successfully wrote content to '{filename}' in the workspace."
    except Exception as e:
        return f"An error occurred while writing the file: {e}"