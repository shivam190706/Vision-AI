import pyautogui
import psutil
import subprocess
import os
import time
from datetime import datetime

# ✅ Safety setting — move mouse to corner to abort
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

# ✅ Common app paths on Windows
APP_PATHS = {
    "chrome": os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
    "vscode": os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Microsoft VS Code", "Code.exe"),
    "notepad": r"C:\Windows\System32\notepad.exe",
    "calculator": r"C:\Windows\System32\calc.exe",
    "explorer": r"C:\Windows\explorer.exe",
    "word": r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
    "excel": r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
}

def open_app(app_name: str) -> str:
    """Open an application by name."""
    app_name = app_name.lower().strip()

    # ✅ Check known apps
    for key, path in APP_PATHS.items():
        if key in app_name:
            if os.path.isfile(path):
                subprocess.Popen(path)
                return f"✅ Opening {key}!"
            else:
                return f"❌ {key} not found at {path}"

    # ✅ Try opening via Windows search
    try:
        subprocess.Popen(["cmd", "/c", "start", app_name])
        return f"✅ Trying to open {app_name}!"
    except Exception as e:
        return f"❌ Could not open {app_name}: {str(e)}"

def close_app(app_name: str) -> str:
    """Close an application by name."""
    app_name = app_name.lower().strip()
    closed = []
    for proc in psutil.process_iter(['name']):
        if app_name in proc.info['name'].lower():
            proc.kill()
            closed.append(proc.info['name'])
    if closed:
        return f"✅ Closed: {', '.join(closed)}"
    return f"❌ No process found for {app_name}"

def type_text(text: str) -> str:
    """Type text using keyboard."""
    try:
        time.sleep(0.5)
        pyautogui.typewrite(text, interval=0.05)
        return f"✅ Typed: {text}"
    except Exception as e:
        return f"❌ Could not type: {str(e)}"

def take_screenshot() -> str:
    """Take a screenshot and save it."""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(os.path.expanduser("~"), "Desktop", f"vision_{timestamp}.png")
        screenshot = pyautogui.screenshot()
        screenshot.save(path)
        return f"✅ Screenshot saved to Desktop as vision_{timestamp}.png"
    except Exception as e:
        return f"❌ Screenshot failed: {str(e)}"

def scroll(direction: str, amount: int = 3) -> str:
    """Scroll up or down."""
    try:
        if "down" in direction:
            pyautogui.scroll(-amount * 100)
            return f"✅ Scrolled down"
        else:
            pyautogui.scroll(amount * 100)
            return f"✅ Scrolled up"
    except Exception as e:
        return f"❌ Scroll failed: {str(e)}"

def press_key(key: str) -> str:
    """Press a keyboard key."""
    try:
        pyautogui.press(key)
        return f"✅ Pressed {key}"
    except Exception as e:
        return f"❌ Key press failed: {str(e)}"

def hotkey(keys: str) -> str:
    """Press a keyboard hotkey like ctrl+c."""
    try:
        keys_list = keys.lower().replace(" ", "").split("+")
        pyautogui.hotkey(*keys_list)
        return f"✅ Pressed {keys}"
    except Exception as e:
        return f"❌ Hotkey failed: {str(e)}"

def execute_computer_command(command: str) -> str:
    """Parse and execute computer control commands."""
    command = command.lower()

    # Open app
    if "open" in command:
        app = command.replace("open", "").strip()
        return open_app(app)

    # Close app
    elif "close" in command:
        app = command.replace("close", "").strip()
        return close_app(app)

    # Type text
    elif "type" in command:
        text = command.replace("type", "").strip()
        return type_text(text)

    # Screenshot
    elif "screenshot" in command or "capture screen" in command:
        return take_screenshot()

    # Scroll
    elif "scroll" in command:
        direction = "down" if "down" in command else "up"
        return scroll(direction)

    # Copy
    elif "copy" in command:
        return hotkey("ctrl+c")

    # Paste
    elif "paste" in command:
        return hotkey("ctrl+v")

    # Volume
    elif "volume up" in command:
        return hotkey("volumeup")

    elif "volume down" in command:
        return hotkey("volumedown")

    # Mute
    elif "mute" in command:
        return hotkey("volumemute")

    else:
        return f"❌ Unknown command: {command}"