import os
import subprocess
import webbrowser
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"

# Friendly name -> what Windows should launch
APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "chrome": "chrome.exe",
        "whatsapp": "whatsapp:",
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
    answer = input(f"  [confirm] Open {key}? (y/n): ").strip().lower()
    if answer != "y":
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

    answer = input(f"  [confirm] CLOSE {key}? Unsaved work may be lost. (y/n): ").strip().lower()
    if answer != "y":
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
    answer = input(f"  [confirm] Open {url} in your browser? (y/n): ").strip().lower()
    if answer != "y":
        return "The user said no. Action cancelled."

    webbrowser.open(url)
    return f"Opened {url}."


config = types.GenerateContentConfig(
    tools=[open_app, close_app, open_website],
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
    reply = chat.send_message(user_text)
    print("Assistant:", reply.text or "")
