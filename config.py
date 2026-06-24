import os
from dotenv import load_dotenv

load_dotenv()

def get_secret(key: str) -> str:
    """Get secret from Streamlit secrets or environment variables."""
    try:
        import streamlit as st
        return st.secrets[key]
    except:
        return os.getenv(key)