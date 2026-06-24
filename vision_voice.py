import sounddevice as sd
import numpy as np
import speech_recognition as sr
import asyncio
import edge_tts
import os
import time
import wave
import re
import datetime
import hashlib
import subprocess
import webbrowser
import threading
import ctypes
import ctypes.wintypes
from pathlib import Path
from agent import chat

# ✅ Smart clap detection settings
SAMPLE_RATE = 44100
BLOCK_MS = 40
SPIKE_RATIO = 10.0
COOLDOWN_S = 0.45
MIN_DOUBLE_GAP_S = 0.08
MAX_DOUBLE_GAP_S = 0.30
RETRIGGER_RATIO = 0.55
NOISE_FLOOR_ALPHA = 0.992
MIN_RMS = 0.05

# ✅ Apps to open on clap
OPEN_CHROME = True
CHROME_URL = "http://localhost:8501"  # Vision's Streamlit website

# ✅ Voice cache settings
CACHE_DIR = Path(__file__).parent / ".cache" / "vision_voice"
CACHE_ENABLED = True

# ✅ User name
USER_NAME = "Shivam"

# ============================
# 🔊 VOICE / TTS
# ============================

_stop_audio = threading.Event()

def _play_mp3_windows(audio_path: str, duration: int):
    """Play MP3 using Windows MCI — stoppable."""
    alias = "vision_audio"
    ctypes.windll.winmm.mciSendStringW(f"open \"{audio_path}\" type mpegvideo alias {alias}", None, 0, None)
    ctypes.windll.winmm.mciSendStringW(f"play {alias}", None, 0, None)
    
    start = time.monotonic()
    while time.monotonic() - start < duration:
        if _stop_audio.is_set():
            break
        time.sleep(0.1)
    
    ctypes.windll.winmm.mciSendStringW(f"stop {alias}", None, 0, None)
    ctypes.windll.winmm.mciSendStringW(f"close {alias}", None, 0, None)

def get_cache_path(text: str) -> Path:
    """Get cache file path for a given text."""
    key = hashlib.sha256(text.encode()).hexdigest()[:24]
    return CACHE_DIR / f"{key}.mp3"

async def speak_async(text: str):
    """Generate and play TTS audio."""
    global _stop_audio
    _stop_audio.clear()

    audio_path = os.path.join(os.path.dirname(__file__), "response.mp3")
    cache_path = get_cache_path(text)

    if CACHE_ENABLED and cache_path.is_file():
        audio_path = str(cache_path)
    else:
        communicate = edge_tts.Communicate(text, voice="en-GB-RyanNeural")
        await communicate.save(audio_path)
        if CACHE_ENABLED:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            import shutil
            shutil.copy(audio_path, str(cache_path))

    word_count = len(text.split())
    wait_seconds = max(3, int(word_count / 3) + 2)

    # ✅ Play audio in background thread
    audio_thread = threading.Thread(
        target=_play_mp3_windows,
        args=(audio_path, wait_seconds),
        daemon=True
    )
    audio_thread.start()

    # ✅ Wait before listening to avoid picking up start of speech
    time.sleep(1.5)

    # ✅ Listen for "stop" keyword while audio plays
    def listen_for_stop():
        recognizer = sr.Recognizer()
        blocksize = int(SAMPLE_RATE * BLOCK_MS / 1000)
        wav_path = os.path.join(os.path.dirname(__file__), "interrupt.wav")

        deadline = time.monotonic() + (wait_seconds - 1.5)
        while time.monotonic() < deadline:
            if _stop_audio.is_set():
                return

            # Record a short burst
            audio_data = sd.rec(
                int(1.5 * SAMPLE_RATE),
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype=np.int16
            )
            sd.wait()

            # Save to wav
            with wave.open(wav_path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(audio_data.tobytes())

            # Transcribe
            try:
                with sr.AudioFile(wav_path) as source:
                    audio = recognizer.record(source)
                    heard = recognizer.recognize_google(audio).lower()
                    print(f"Heard during speech: {heard}")

                    # ✅ Stop keywords
                    if any(word in heard for word in ["stop", "pause", "quiet", "enough", "wait"]):
                        print("\n🛑 Stop keyword detected!")
                        _stop_audio.set()
                        return
            except:
                continue

    # ✅ Run stop listener in background thread
    stop_thread = threading.Thread(target=listen_for_stop, daemon=True)
    stop_thread.start()

    audio_thread.join(timeout=wait_seconds + 1)

def speak(text: str):
    """Convert text to speech and play it."""
    print(f"\n✦ Vision: {text}\n")
    try:
        clean_text = (text
            .replace("*", "")
            .replace("#", "")
            .replace("✅", "good")
            .replace("❌", "error")
            .replace("🌐", "")
            .replace("📧", "")
            .replace("📄", "")
            .replace("✦", "")
        )
        asyncio.run(speak_async(clean_text))
    except Exception as e:
        print(f"Voice error: {e}")

# ============================
# 🎤 AUDIO / RECORDING
# ============================

def record_audio(duration=6) -> np.ndarray:
    """Record audio and return numpy array."""
    audio = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype=np.int16
    )
    sd.wait()
    return audio

def listen(duration=6) -> str:
    """Record and transcribe speech."""
    print(f"🎤 Listening...")
    audio_data = record_audio(duration)

    wav_path = os.path.join(os.path.dirname(__file__), "input.wav")
    with wave.open(wav_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio_data.tobytes())

    recognizer = sr.Recognizer()
    with sr.AudioFile(wav_path) as source:
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.record(source)
        try:
            text = recognizer.recognize_google(audio)
            print(f"You said: {text}")
            return text.lower()
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            print("❌ Speech service unavailable.")
            return ""

# ============================
# 👏 CLAP DETECTION
# ============================

def detect_clap() -> bool:
    """Smart double clap detection using dynamic noise floor."""
    print("\n👏 Listening for double clap...")

    blocksize = int(SAMPLE_RATE * BLOCK_MS / 1000)
    noise_floor = 1e-4
    first_clap_time = None
    spike_armed = True
    last_logged = 0.0

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=blocksize,
    ) as stream:
        while True:
            data, _ = stream.read(blocksize)
            level = float(np.sqrt(np.mean(data.astype(np.float64)**2)))

            if level < noise_floor * 2.2:
                noise_floor = NOISE_FLOOR_ALPHA * noise_floor + (1.0 - NOISE_FLOOR_ALPHA) * level
                noise_floor = max(noise_floor, 1e-7)

            threshold = max(noise_floor * SPIKE_RATIO, MIN_RMS)
            now = time.monotonic()

            if level < threshold * RETRIGGER_RATIO:
                spike_armed = True

            if spike_armed and level >= threshold and (now - last_logged) >= COOLDOWN_S:
                spike_armed = False

                if first_clap_time is None:
                    first_clap_time = now
                    print(f"👏 First clap! (level: {level:.4f})")
                else:
                    gap = now - first_clap_time
                    if gap < MIN_DOUBLE_GAP_S:
                        pass
                    elif gap <= MAX_DOUBLE_GAP_S:
                        print(f"👏 Second clap! (gap: {gap:.3f}s)")
                        return True
                    else:
                        first_clap_time = now
                        print(f"👏 First clap reset (too slow: {gap:.3f}s)")

# ============================
# 🚀 OPEN APPS ON CLAP
# ============================

def open_chrome():
    """Open Chrome with Vision's website."""
    if not OPEN_CHROME:
        return
    try:
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
        chrome = next((p for p in chrome_paths if os.path.isfile(p)), None)
        if chrome:
            subprocess.Popen(
                [chrome, "--new-window", CHROME_URL],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            print(f"🌐 Vision website opened!")
        else:
            webbrowser.open(CHROME_URL)
    except Exception as e:
        print(f"Chrome error: {e}")

def run_on_clap_actions():
    """Run all clap actions in background thread."""
    threading.Thread(target=open_chrome, daemon=True).start()

# ============================
# 🧹 TEXT CLEANING
# ============================

def clean_for_voice(text: str) -> str:
    """Remove URLs and markdown from text."""
    text = re.sub(r'http\S+', '', text)
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    text = re.sub(r' +', ' ', text).strip()
    return text

def trim_response(text: str, max_words: int = 50) -> str:
    """Trim response to max words."""
    words = text.split()
    if len(words) > max_words:
        return ' '.join(words[:max_words]) + '.'
    return text

# ============================
# 🕐 GREETING
# ============================

def get_greeting() -> str:
    hour = datetime.datetime.now().hour
    if 5 <= hour < 12:
        return "Good morning"
    elif 12 <= hour < 17:
        return "Good afternoon"
    elif 17 <= hour < 21:
        return "Good evening"
    else:
        return "Good night"

# ============================
# 💬 ACTIVE SESSION
# ============================

def active_session():
    """Keep Vision awake and answering until user says goodbye."""
    silent_count = 0

    while True:
        time.sleep(1.5)
        command = listen(duration=6)

        if not command:
            silent_count += 1
            if silent_count >= 3:
                speak("I'm here whenever you're ready.")
                silent_count = 0
            continue

        silent_count = 0

        # ✅ Full shutdown — checked FIRST before LLM
        if any(word in command for word in ["power off", "shut down", "shutdown", "terminate", "close vision"]):
            speak("Goodbye Shivam. Vision is shutting down.")
            os._exit(0)

        # ✅ Sleep command — checked SECOND
        if any(word in command for word in [
            "goodbye", "bye", "sleep",
            "exit", "quit", "go to sleep", "that's all",
            "thank you", "thanks"
        ]):
            speak("Alright, going to sleep. Double clap to wake me up.")
            return

        # ✅ Only THEN send to LLM
        print(f"\n⚙️ Processing: {command}")
        response = chat(command, session_id="voice")
        response = clean_for_voice(response)
        response = trim_response(response, max_words=50)
        speak(response)

# ============================
# 🚀 MAIN
# ============================

def run():
    greeting = get_greeting()
    print(f"✦ Vision Activated — Double clap to wake me up")

    while True:
        detect_clap()
        threading.Thread(target=run_on_clap_actions, daemon=True).start()
        time.sleep(0.5)
        speak(f"{greeting} {USER_NAME}, how can I help you?")
        active_session()

if __name__ == "__main__":
    run()