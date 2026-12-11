import os
import re
import urllib.parse
import logging
import subprocess
import webbrowser
import ctypes
import time
from pathlib import Path
from PIL import ImageGrab
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"
# Write a timestamped record of every decision to assistant.log
logging.basicConfig(
    filename="assistant.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

# Friendly name -> what Windows should launch
APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "chrome": "chrome.exe",
    "whatsapp": "whatsapp:",
    "settings": "ms-settings:",
    "task manager": "taskmgr.exe",
    "file explorer": "explorer.exe",
    "edge": "msedge.exe",
    "snipping tool": "snippingtool.exe",
}

# Friendly name -> Windows process name (used for closing)
PROCESSES = {
    "notepad": "Notepad.exe",
    "calculator": "CalculatorApp.exe",
    "paint": "mspaint.exe",
    "chrome": "chrome.exe",
    "whatsapp": "WhatsApp.Root.exe",
}


def open_app(app_name: str) -> str:
    """Open an application on the user's laptop. Use ONLY when the user asks to open, launch or start an app.
    Args:
        app_name: Name of the app, for example notepad, calculator, paint, chrome or whatsapp.
    """
    key = app_name.lower().strip()
    if key not in APPS:
        return f"I don't know how to open '{app_name}'. Known apps: {', '.join(APPS)}"

    # Safety: always ask before acting
    if not confirm(f"Open {key}?"):
        return "The user said no. Action cancelled."

    try:
        os.startfile(APPS[key])
        return f"Opened {key}."
    except OSError as e:
        return f"Failed to open {key}: {e}"


def close_app(app_name: str) -> str:
    """Close a running application on the user's laptop. Use ONLY when the user asks to close, quit or exit an app.

    Args:
        app_name: Name of the app, for example notepad, calculator, paint, chrome or whatsapp.
    """
    key = app_name.lower().strip()
    if key not in PROCESSES:
        return f"I don't know how to close '{app_name}'. Known apps: {', '.join(PROCESSES)}"

    if not confirm(f"CLOSE {key}? Unsaved work may be lost."):
        return "The user said no. Action cancelled."
    result = subprocess.run(
        ["taskkill", "/IM", PROCESSES[key]], capture_output=True, text=True
    )
    if result.returncode == 0:
        return f"Closed {key}."
    return f"Could not close {key} (it may not be running)."


# Friendly name -> address
SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "linkedin": "https://www.linkedin.com",
    "leetcode": "https://leetcode.com",
    "stackoverflow": "https://stackoverflow.com",
}


def open_website(site: str) -> str:
    """Open a website in the user's default browser. Use ONLY when the user asks to open, visit or go to a website.

    Args:
        site: A site name such as youtube, google, github or gmail, or a full web address starting with https://
    """
    # Known name -> its address; otherwise treat the input as an address
    url = SITES.get(site.lower().strip(), site.strip())

    # Validation: only allow normal web addresses
    if not url.startswith(("https://", "http://")):
        return f"'{site}' is not a known site or a valid web address."

    # Show the REAL address so you can see where it will go
    if not confirm(f"Open {url} in your browser?"):
        return "The user said no. Action cancelled."

    webbrowser.open(url)
    return f"Opened {url}."


def confirm(message: str) -> bool:
    """Ask y/n in the terminal. True only if the user typed y."""
    answer = input(f"  [confirm] {message} (y/n): ").strip().lower()
    approved = answer == "y"
    logging.info("%s -> %s", message, "APPROVED" if approved else "DENIED")
    return approved

# Windows codes for the keyboard's media keys
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF


def press_key(vk_code: int, times: int = 1) -> None:
    """Simulate pressing a keyboard key (down, then up)."""
    for _ in range(times):
        ctypes.windll.user32.keybd_event(vk_code, 0, 0, 0)  # key down
        ctypes.windll.user32.keybd_event(vk_code, 0, 2, 0)  # key up
        time.sleep(0.02)


def change_volume(direction: str, steps: int = 5) -> str:
    """Raise or lower the laptop speaker volume. Use ONLY when the user asks to change the volume.

    Args:
        direction: Either "up" or "down".
        steps: How many steps to change. Each step is about 2 percent. Default 5, about 10 percent.
    """
    direction = direction.lower().strip()
    if direction not in ("up", "down"):
        return "direction must be 'up' or 'down'."

    steps = max(1, min(int(steps), 25))  # clamp between 1 and 25
    if not confirm(f"Turn volume {direction} by about {steps * 2}%?"):
        return "The user said no. Action cancelled."

    press_key(VK_VOLUME_UP if direction == "up" else VK_VOLUME_DOWN, steps)
    return f"Volume turned {direction} by about {steps * 2}%."


def toggle_mute() -> str:
    """Mute or unmute the laptop speakers. Use ONLY when the user asks to mute or unmute."""
    if not confirm("Toggle mute?"):
        return "The user said no. Action cancelled."
    press_key(VK_VOLUME_MUTE)
    return "Toggled mute."


def take_screenshot() -> str:
    """Take a screenshot of the whole screen and save it. Use ONLY when the user asks for a screenshot."""
    if not confirm("Take a screenshot of your screen?"):
        return "The user said no. Action cancelled."

    folder = Path.home() / "Pictures" / "assistant_screenshots"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"screenshot_{time.strftime('%Y%m%d_%H%M%S')}.png"
    ImageGrab.grab(all_screens=True).save(path)
    return f"Screenshot saved to {path}"


def lock_screen() -> str:
    """Lock the laptop screen. Use ONLY when the user asks to lock the computer."""
    if not confirm("Lock your screen now?"):
        return "The user said no. Action cancelled."
    ctypes.windll.user32.LockWorkStation()
    return "Screen locked."


# Only these folders can be searched
FOLDERS = {
    "desktop": Path.home() / "Desktop",
    "downloads": Path.home() / "Downloads",
    "documents": Path.home() / "Documents",
}


def describe_file(path: Path, full: bool = False) -> str:
    """One line about a file: name (or full path), size and last-modified time."""
    stat = path.stat()
    modified = time.strftime("%d-%m-%Y %H:%M", time.localtime(stat.st_mtime))
    label = str(path) if full else path.name
    return f"{label} ({stat.st_size / 1024:.0f} KB, modified {modified})"


def list_folder(folder: str = "downloads", limit: int = 10) -> str:
    """List the most recently modified files in the Desktop, Downloads or Documents folder. Use when the user asks what is in a folder or asks for the latest file.

    Args:
        folder: One of "desktop", "downloads" or "documents".
        limit: How many files to show, newest first. Default 10, maximum 30.
    """
    base = FOLDERS.get(folder.lower().strip())
    if base is None:
        return f"Unknown folder '{folder}'. Choose from: {', '.join(FOLDERS)}."
    if not base.exists():
        return f"The {folder} folder was not found at {base}."

    limit = max(1, min(int(limit), 30))
    try:
        files = [
            p for p in base.iterdir()
            if p.is_file() and not p.name.startswith(".") and p.name.lower() != "desktop.ini"
        ]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        if not files:
            return f"No files found in {folder}."
        return "\n".join(describe_file(p) for p in files[:limit])
    except OSError as e:
        return f"Could not read {folder}: {e}"


def find_file(name_contains: str, folder: str = "downloads") -> str:
    """Search a folder and its subfolders for files whose name contains some text. Use when the user asks to find a file.

    Args:
        name_contains: Part of the file name, for example "resume" or "invoice".
        folder: One of "desktop", "downloads" or "documents".
    """
    base = FOLDERS.get(folder.lower().strip())
    if base is None:
        return f"Unknown folder '{folder}'. Choose from: {', '.join(FOLDERS)}."
    if not base.exists():
        return f"The {folder} folder was not found at {base}."

        # "Ananya Rayanagoudra" -> ["ananya", "rayanagoudra"]
    words = re.findall(r"[a-z0-9]+", name_contains.lower())
    if not words:
        return "Please give part of a file name to search for."

    matches = []
    try:
        for count, p in enumerate(base.rglob("*")):
            if count > 20000:  # safety cap on how many items we scan
                break
            # Break the file name into words the same way, then require every search word
            name = " ".join(re.findall(r"[a-z0-9]+", p.name.lower()))
            if all(w in name for w in words) and p.is_file():
                matches.append(p)
        matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError as e:
        return f"Search failed: {e}"

    if not matches:
        return f"No file with '{name_contains}' in its name was found in {folder}."
    return "\n".join(describe_file(p, full=True) for p in matches[:10])


def web_search(query: str) -> str:
    """Search Google for something in the user's browser. Use ONLY when the user asks to search or look something up online.

    Args:
        query: The words to search for.
    """
    url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query.strip())
    if not confirm(f"Search Google for '{query}'?"):
        return "The user said no. Action cancelled."
    webbrowser.open(url)
    return f"Opened a Google search for '{query}'."


def open_folder(folder: str) -> str:
    """Open the Desktop, Downloads or Documents folder in File Explorer. Use ONLY when the user asks to open a folder.

    Args:
        folder: One of "desktop", "downloads" or "documents".
    """
    base = FOLDERS.get(folder.lower().strip())
    if base is None or not base.exists():
        return f"Unknown or missing folder '{folder}'. Choose from: {', '.join(FOLDERS)}."
    os.startfile(base)
    return f"Opened the {folder} folder."

def get_time_and_date() -> str:
    """Tell the current date and time on this laptop. Use when the user asks what the time or date is."""
    return time.strftime("%A, %d %B %Y, %I:%M %p")

# Notes are saved in a text file next to agent.py
NOTES_FILE = Path(__file__).with_name("notes.txt")


def add_note(text: str) -> str:
    """Save a short note for the user. Use ONLY when the user asks to take a note or remember something.

    Args:
        text: The note to save.
    """
    line = f"{time.strftime('%d-%m-%Y %H:%M')}  {text.strip()}\n"
    with open(NOTES_FILE, "a", encoding="utf-8") as f:  # "a" = add to the end
        f.write(line)
    return "Note saved."


def read_notes() -> str:
    """Read back the user's saved notes. Use when the user asks to see their notes."""
    if not NOTES_FILE.exists():
        return "You have no notes yet."
    return NOTES_FILE.read_text(encoding="utf-8")[-3000:]  # only the last 3000 characters


config = types.GenerateContentConfig(
        tools=[
            open_app, close_app, open_website,
        change_volume, toggle_mute, take_screenshot, lock_screen,
        list_folder, find_file,
        web_search, open_folder,
        get_time_and_date,add_note, read_notes,
    ],
    system_instruction=(
        "You are a laptop assistant. Use your tools to do what the user asks. "
        "Only call a tool that matches the request exactly: never use open_app to close "
        "or restart something. If no tool can do what is asked, say so. Keep replies short."
    ),
)
chat = client.chats.create(model=MODEL, config=config)

print("Assistant ready. Type 'exit' to quit.")
while True:
    user_text = input("You: ").strip()
    if user_text.lower() in ("exit", "quit"):
        break
    if not user_text:
        continue
    try:
        reply = chat.send_message(user_text)
        print("Assistant:", reply.text or "(no text reply)")
    except Exception as e:
        logging.error("Gemini error: %s", e)
        print(f"Assistant: Sorry, something went wrong ({type(e).__name__}). Try again.")
