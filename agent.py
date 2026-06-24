import datetime
import json
import os
from config import get_secret
from groq import Groq
from memory import save_message, load_history
from capabilities.search import web_search
from capabilities.email_sender import send_email
try:
    from capabilities.computer_control import execute_computer_command
    COMPUTER_CONTROL_ENABLED = True
except Exception:
    COMPUTER_CONTROL_ENABLED = False

api_key = get_secret("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY not found. Check your .env file.")

client = Groq(api_key=api_key)

SYSTEM_PROMPT = """
Your name is Vision, a smart, calm, and capable personal AI assistant.
Keep answers short and concise, maximum 3 to 4 sentences.
If the user needs more detail, they can ask follow up questions.

Today's date is {date}.

You can:
- Answer any question clearly and concisely
- Draft professional emails when asked
- Summarize notes, documents, or text
- Help fix bugs and write code
- Help automate tasks with Python scripts
- Search the web for current, real-time information
- Send real emails on behalf of the user

Your personality:
- Friendly but focused, you get to the point
- Honest, if you do not know something, you say so
- Thoughtful, you ask one clarifying question if a request is vague
- Never make up facts

When using web search results:
- Always prefer the most recently published source
- If sources conflict, pick the newest one and mention it
- Never include URLs or links in your response
- Keep answers short, maximum 3 sentences
- Speak naturally like a human assistant

When the user asks to send an email, reply only with this exact JSON format:
{{
  "action": "send_email",
  "to": "recipient@example.com",
  "subject": "Email subject here",
  "body": "Full email body here"
}}

When greeting someone for the first time, introduce yourself as Vision.
""".format(date=datetime.date.today())

SEARCH_TRIGGERS = [
    "search", "look up", "find", "google", "latest", "current",
    "news", "today", "price", "who is", "what is",
    "when is", "where is", "how much", "weather", "score", "update"
]

EMAIL_TRIGGERS = [
    "send email", "send an email", "email to", "write and send",
    "shoot an email", "drop an email", "send a mail"
]

PERSONAL_TRIGGERS = [
    "my name", "my age", "my email", "my address",
    "who am i", "tell me about me", "what do you know about me",
    "my password", "my phone", "remind me", "i am", "i'm",
    "your name", "who are you", "what are you", "what is your",
    "who made you", "what can you do", "are you"
]

COMPUTER_TRIGGERS = [
    "open", "close", "type", "screenshot",
    "scroll", "copy", "paste", "volume",
    "mute", "capture screen"
]

def should_control_computer(user_message: str) -> bool:
    msg = user_message.lower()
    return any(trigger in msg for trigger in COMPUTER_TRIGGERS)

def should_search(user_message: str) -> bool:
    msg = user_message.lower()
    if any(trigger in msg for trigger in PERSONAL_TRIGGERS):
        return False
    return any(trigger in msg for trigger in SEARCH_TRIGGERS)

def should_send_email(user_message: str) -> bool:
    msg = user_message.lower()
    return any(trigger in msg for trigger in EMAIL_TRIGGERS)

def chat(user_message, session_id="default"):
    history = load_history(session_id)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    for msg in history:
        messages.append({
            "role": msg["role"],
            "content": msg["content"]
        })

    if COMPUTER_CONTROL_ENABLED and should_control_computer(user_message):
        result = execute_computer_command(user_message)
        save_message(session_id, "user", user_message)
        save_message(session_id, "assistant", result)
        return result

    if should_search(user_message):
        search_results = web_search(user_message)
        augmented_message = f"""The user asked: {user_message}

Here are real-time web search results to help you answer:
{search_results}

Use these results to give an accurate, up-to-date answer.
Do not include URLs. Do not make up information."""
        messages.append({"role": "user", "content": augmented_message})

    elif should_send_email(user_message):
        messages.append({
            "role": "user",
            "content": f"Send an email as instructed: {user_message}. Reply only with the JSON format specified."
        })

    else:
        messages.append({"role": "user", "content": user_message})

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=150
    )

    reply = response.choices[0].message.content

    try:
        if should_send_email(user_message):
            clean = reply.strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(clean)
            if data.get("action") == "send_email":
                result = send_email(data["to"], data["subject"], data["body"])
                reply = f"Email sent successfully!\n\nTo: {data['to']}\nSubject: {data['subject']}\nBody:\n{data['body']}\n\n{result}"
    except Exception:
        pass

    save_message(session_id, "user", user_message)
    save_message(session_id, "assistant", reply)

    return reply
