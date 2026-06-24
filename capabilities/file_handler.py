import os
import fitz
import docx
import pandas as pd
from PIL import Image
import io

def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extract text from various file types."""
    ext = os.path.splitext(filename)[1].lower()

    try:
        if ext == ".pdf":
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            text = ""
            for page in doc:
                text += page.get_text()
            return text if text.strip() else "Could not extract text from PDF."

        elif ext == ".txt":
            return file_bytes.decode("utf-8")

        elif ext == ".docx":
            doc = docx.Document(io.BytesIO(file_bytes))
            return "\n".join([para.text for para in doc.paragraphs])

        elif ext == ".csv":
            df = pd.read_csv(io.BytesIO(file_bytes))
            return df.to_string()

        elif ext in [".png", ".jpg", ".jpeg"]:
            return "Image file detected. Vision can describe it if you ask."

        else:
            return f"Unsupported file type: {ext}"

    except Exception as e:
        return f"Error reading file: {str(e)}"