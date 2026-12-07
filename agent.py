import os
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
    ImageGrab.grab().save(path)
    return f"Screenshot saved to {path}"


def lock_screen() -> str:
    """Lock the laptop screen. Use ONLY when the user asks to lock the computer."""
    if not confirm("Lock your screen now?"):
        return "The user said no. Action cancelled."
    ctypes.windll.user32.LockWorkStation()
    return "Screen locked."


config = types.GenerateContentConfig(
    tools=[open_app, close_app, open_website, change_volume, toggle_mute, take_screenshot, lock_screen],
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
