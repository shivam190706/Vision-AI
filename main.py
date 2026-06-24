from audio_recorder_streamlit import audio_recorder
import speech_recognition as sr
import streamlit as st
from agent import chat, should_search, should_send_email
from memory import init_db, clear_history
from capabilities.file_handler import extract_text
import os
from dotenv import load_dotenv

load_dotenv()
init_db()

st.set_page_config(page_title="Vision", page_icon="✦")
st.title("Vision")
st.caption("Your personal AI assistant · Powered by Groq")

with st.sidebar:
    st.markdown("## Vision")
    st.caption("Always thinking. Always here.")
    st.markdown("---")

    st.header("Settings")
    session_id = st.text_input("Session name", value="default")
    if st.button("Clear conversation"):
        clear_history(session_id)
        st.session_state.messages = []
        st.session_state.file_context = None
        st.success("Cleared!")

    st.markdown("---")
    st.markdown("**What Vision can do**")
    st.markdown("- Answer any question")
    st.markdown("- Search the web in real-time")
    st.markdown("- Upload and summarize files")
    st.markdown("- Send real emails")
    st.markdown("- Fix bugs and write code")
    st.markdown("- Automate tasks")

    st.markdown("---")
    st.markdown("**Status**")
    if os.getenv("TAVILY_API_KEY"):
        st.success("Web search: ON")
    else:
        st.warning("Web search: OFF")
    if os.getenv("EMAIL_ADDRESS"):
        st.success("Email sending: ON")
    else:
        st.warning("Email sending: OFF")

    st.markdown("---")
    st.markdown("**Attach a File**")
    uploaded_file = st.file_uploader(
        "Upload a file",
        type=["pdf", "txt", "docx", "csv", "png", "jpg", "jpeg"],
        label_visibility="collapsed"
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.read()
        extracted = extract_text(file_bytes, uploaded_file.name)
        st.session_state.file_context = extracted
        st.success(f"{uploaded_file.name} attached!")
        st.caption("Now ask Vision anything about it in the chat.")

    if st.session_state.get("file_context"):
        if st.button("Remove attached file"):
            st.session_state.file_context = None
            st.success("File removed!")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "file_context" not in st.session_state:
    st.session_state.file_context = None
if "last_audio" not in st.session_state:
    st.session_state.last_audio = None

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Mic button and chat input
col1, col2 = st.columns([0.9, 0.1])

with col2:
    audio_bytes = audio_recorder(
        text="",
        recording_color="#e74c3c",
        neutral_color="#2c3e50",
        icon_name="microphone",
        icon_size="2x"
    )

with col1:
    text_prompt = st.chat_input("Ask Vision anything...")

# Handle voice input
prompt = None

if audio_bytes and audio_bytes != st.session_state.last_audio:
    st.session_state.last_audio = audio_bytes
    recognizer = sr.Recognizer()
    try:
        wav_path = "temp_audio.wav"
        with open(wav_path, "wb") as f:
            f.write(audio_bytes)
        with sr.AudioFile(wav_path) as source:
            recognizer.adjust_for_ambient_noise(source)
            audio_data = recognizer.record(source)
            prompt = recognizer.recognize_google(audio_data)
            st.toast(f"You said: {prompt}")
    except sr.UnknownValueError:
        st.warning("Could not understand audio. Please try again.")
    except Exception as e:
        st.warning(f"Audio error: {str(e)}")

# Use text prompt if no voice
if not prompt and text_prompt:
    prompt = text_prompt

# Process prompt
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    if st.session_state.file_context:
        full_prompt = f"{prompt}\n\nUse this file content to answer:\n\n{st.session_state.file_context}"
    else:
        full_prompt = prompt

    if should_send_email(prompt):
        spinner_msg = "Vision is sending email..."
    elif should_search(prompt):
        spinner_msg = "Vision is searching the web..."
    else:
        spinner_msg = "Vision is thinking..."

    with st.spinner(spinner_msg):
        reply = chat(full_prompt, session_id)

    with st.chat_message("assistant"):
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})