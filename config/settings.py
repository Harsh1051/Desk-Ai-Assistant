import os
import sys
from pathlib import Path

# Base project directory
BASE_DIR = Path(__file__).resolve().parent.parent

def _load_env_file(env_path: Path):
    """Loads key=value pairs from a .env file into os.environ if not already set."""
    if not env_path.is_file():
        return
    try:
        # Try python-dotenv first if installed
        import dotenv
        dotenv.load_dotenv(dotenv_path=env_path)
    except ImportError:
        # Fallback manual parser (zero-dependency)
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k and k not in os.environ:
                    os.environ[k] = v

# Load .env on import
_load_env_file(BASE_DIR / ".env")

# ========================================================
# Gemini Model Configuration
# ========================================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
try:
    GEMINI_TIMEOUT = float(os.getenv("GEMINI_TIMEOUT", "15.0"))
except ValueError:
    GEMINI_TIMEOUT = 15.0


def update_gemini_model(model_name: str) -> bool:
    """Updates the active Gemini language model in memory and persists to .env file."""
    global GEMINI_MODEL
    if not model_name or not isinstance(model_name, str):
        return False
    clean_name = model_name.strip()
    if clean_name.startswith("models/"):
        clean_name = clean_name[len("models/"):]
    GEMINI_MODEL = clean_name
    os.environ["GEMINI_MODEL"] = clean_name

    env_path = BASE_DIR / ".env"
    if env_path.is_file():
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            model_set = False
            new_lines = []
            for line in lines:
                if line.strip().startswith("GEMINI_MODEL="):
                    new_lines.append(f"GEMINI_MODEL={clean_name}\n")
                    model_set = True
                else:
                    new_lines.append(line)
            if not model_set:
                new_lines.append(f"GEMINI_MODEL={clean_name}\n")
            with open(env_path, "w", encoding="utf-8") as f:
                f.writelines(new_lines)
        except Exception as e:
            import logging
            logging.getLogger("config.settings").warning("Could not write GEMINI_MODEL to .env: %s", e)
    return True

# ========================================================
# Intent Schema Allowlist
# ========================================================
ALLOWED_INTENTS = {
    "OPEN_APPLICATION",
    "OPEN_WEBSITE",
    "PLAY_MUSIC",
    "MUSIC_TASTE",
    "SYSTEM_VOLUME",
    "SYSTEM_DIAGNOSTICS",
    "SYSTEM_CONTROL",
    "TAKE_SCREENSHOT",
    "TIME_QUERY",
    "DATE_QUERY",
    "CONVERT_UNITS",
    "KNOWLEDGE_QUERY",
    "MEMORY_OPERATION",
    "GENERAL_CONVERSATION",
    "NEEDS_CLARIFICATION",
    "UNKNOWN",
}

# ========================================================
# Security Boundary: Supported Applications Allowlist
# Gemini output MUST map to one of these predefined apps.
# Arbitrary executable paths or commands are strictly rejected.
# ========================================================
SUPPORTED_APPLICATIONS = {
    "notepad": {
        "name": "Notepad",
        "command": "start notepad.exe"
    },
    "calculator": {
        "name": "Calculator",
        "command": "start calc.exe"
    },
    "command_prompt": {
        "name": "Command Prompt",
        "command": "start cmd.exe"
    },
    "powershell": {
        "name": "PowerShell",
        "command": "start powershell.exe"
    },
    "paint": {
        "name": "MS Paint",
        "command": "start mspaint.exe"
    },
    "file_explorer": {
        "name": "File Explorer",
        "command": "start explorer.exe"
    },
    "task_manager": {
        "name": "Task Manager",
        "command": "start taskmgr.exe"
    },
    "control_panel": {
        "name": "Control Panel",
        "command": "start control.exe"
    },
    "camera": {
        "name": "Camera",
        "command": "start microsoft.windows.camera:"
    },
    "settings": {
        "name": "Settings",
        "command": "start ms-settings:"
    },
    "vlc": {
        "name": "VLC",
        "command": "start vlc"
    },
    "chrome": {
        "name": "Google Chrome",
        "command": "start chrome"
    }
}

APPLICATION_ALIASES = {
    "notepad": "notepad",
    "calc": "calculator",
    "calculator": "calculator",
    "kalkulator": "calculator",
    "कैलकुलेटर": "calculator",
    "cmd": "command_prompt",
    "terminal": "command_prompt",
    "command prompt": "command_prompt",
    "command_prompt": "command_prompt",
    "कमांड प्रॉम्प्ट": "command_prompt",
    "powershell": "powershell",
    "power shell": "powershell",
    "paint": "paint",
    "mspaint": "paint",
    "ms paint": "paint",
    "पेंट": "paint",
    "explorer": "file_explorer",
    "file explorer": "file_explorer",
    "file_explorer": "file_explorer",
    "files": "file_explorer",
    "this pc": "file_explorer",
    "my computer": "file_explorer",
    "task manager": "task_manager",
    "task_manager": "task_manager",
    "taskmgr": "task_manager",
    "टास्क मैनेजर": "task_manager",
    "control panel": "control_panel",
    "control_panel": "control_panel",
    "control": "control_panel",
    "camera": "camera",
    "webcam": "camera",
    "कैमरा": "camera",
    "settings": "settings",
    "windows settings": "settings",
    "ms-settings": "settings",
    "सेटिंग्स": "settings",
    "vlc": "vlc",
    "vlc player": "vlc",
    "chrome": "chrome",
    "google chrome": "chrome",
    "browser": "chrome",
    "ब्राउज़र": "chrome",
}

# ========================================================
# Supported Websites Allowlist
# ========================================================
SUPPORTED_WEBSITES = {
    "youtube": {
        "name": "YouTube",
        "url": "https://www.youtube.com"
    },
    "google": {
        "name": "Google",
        "url": "https://www.google.com"
    },
    "stackoverflow": {
        "name": "Stack Overflow",
        "url": "https://stackoverflow.com"
    },
    "github": {
        "name": "GitHub",
        "url": "https://github.com"
    }
}

WEBSITE_ALIASES = {
    "youtube": "youtube",
    "yt": "youtube",
    "google": "google",
    "search": "google",
    "stackoverflow": "stackoverflow",
    "stack overflow": "stackoverflow",
    "stack_overflow": "stackoverflow",
    "github": "github",
    "git hub": "github",
}

# Supported volume actions
SUPPORTED_VOLUME_ACTIONS = {"up", "down", "mute"}
