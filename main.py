
import os
import sqlite3
import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from pydantic import BaseModel

from google import genai
from google.genai import types

from pypdf import PdfReader
from docx import Document
from io import BytesIO

# Load environment variables
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY or API_KEY == "YOUR_ACTUAL_API_KEY":
    raise RuntimeError("Add your Gemini API key to the .env file.")

client = genai.Client(api_key=API_KEY)

# App setup
app = FastAPI(title="Nova AI")

BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nova")

DB_PATH = BASE_DIR / "nova.db"

PERSONALITY = """
You are Nova, a friendly, intelligent, all-purpose AI assistant.
Your theme is black and green, but your personality is warm and helpful.
Answer clearly, accurately, and naturally.
Explain difficult topics in simple language.
Be honest when you do not know something.
"""

# Database setup
def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def setup_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT DEFAULT 'New conversation',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER,
                role TEXT,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER,
                filename TEXT,
                content TEXT
            )
        """)


setup_database()


class ChatRequest(BaseModel):
    conversation_id: int
    message: str


# Home page
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


# Create a conversation
@app.post("/api/conversations")
async def create_conversation():
    with get_db() as db:
        cursor = db.execute(
            "INSERT INTO conversations (title) VALUES (?)",
            ("New conversation",)
        )
        conversation_id = cursor.lastrowid

    return {"id": conversation_id, "title": "New conversation"}


# Get conversation history list
@app.get("/api/conversations")
async def get_conversations():
    with get_db() as db:
        rows = db.execute("""
            SELECT c.id, c.title, c.created_at,
                   (SELECT content FROM messages
                    WHERE conversation_id = c.id
                    ORDER BY id DESC LIMIT 1) AS last_message
            FROM conversations c
            ORDER BY c.id DESC
        """).fetchall()

    return [dict(row) for row in rows]


# Get messages in one conversation
@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: int):
    with get_db() as db:
        conversation = db.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        messages = db.execute(
            "SELECT role, content, created_at FROM messages "
            "WHERE conversation_id = ? ORDER BY id",
            (conversation_id,)
        ).fetchall()

    return {
        "conversation": dict(conversation),
        "messages": [dict(message) for message in messages]
    }


# Delete a conversation
@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: int):
    with get_db() as db:
        db.execute(
            "DELETE FROM messages WHERE conversation_id = ?",
            (conversation_id,)
        )
        db.execute(
            "DELETE FROM documents WHERE conversation_id = ?",
            (conversation_id,)
        )
        db.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,)
        )

    return {"success": True}


# Upload and read documents
@app.post("/api/upload/{conversation_id}")
async def upload_document(
    conversation_id: int,
    file: UploadFile = File(...)
):
    allowed = {".pdf", ".docx", ".txt"}
    extension = Path(file.filename).suffix.lower()

    if extension not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX, and TXT files are supported."
        )

    data = await file.read(8 * 1024 * 1024 + 1)

    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File is larger than 8 MB.")

    try:
        if extension == ".pdf":
            reader = PdfReader(BytesIO(data))
            extracted = "\n".join(
                page.extract_text() or "" for page in reader.pages
            )

        elif extension == ".docx":
            document = Document(BytesIO(data))
            extracted = "\n".join(
                paragraph.text for paragraph in document.paragraphs
            )

        else:
            extracted = data.decode("utf-8", errors="replace")

    except Exception as error:
        logger.exception("Document reading failed")
        raise HTTPException(status_code=400, detail="Could not read this document.")

    if not extracted.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable text found in this document."
        )

    with get_db() as db:
        exists = db.execute(
            "SELECT id FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

        if not exists:
            raise HTTPException(status_code=404, detail="Conversation not found")

        db.execute(
            "INSERT INTO documents (conversation_id, filename, content) "
            "VALUES (?, ?, ?)",
            (conversation_id, file.filename, extracted[:60000])
        )

    return {
        "success": True,
        "filename": file.filename,
        "message": "Document uploaded successfully."
    }


# Chat with Nova
@app.post("/api/chat")
async def chat(request: ChatRequest):
    user_message = request.message.strip()

    if not user_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    with get_db() as db:
        conversation = db.execute(
            "SELECT id FROM conversations WHERE id = ?",
            (request.conversation_id,)
        ).fetchone()

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        db.execute(
            "INSERT INTO messages (conversation_id, role, content) "
            "VALUES (?, ?, ?)",
            (request.conversation_id, "user", user_message)
        )

        history = db.execute(
            "SELECT role, content FROM messages "
            "WHERE conversation_id = ? ORDER BY id DESC LIMIT 20",
            (request.conversation_id,)
        ).fetchall()

        documents = db.execute(
            "SELECT filename, content FROM documents "
            "WHERE conversation_id = ?",
            (request.conversation_id,)
        ).fetchall()

        count = db.execute(
            "SELECT COUNT(*) FROM messages WHERE conversation_id = ?",
            (request.conversation_id,)
        ).fetchone()[0]

        if count == 1:
            title = user_message[:45]
            db.execute(
                "UPDATE conversations SET title = ? WHERE id = ?",
                (title, request.conversation_id)
            )

    history = list(reversed(history))

    contents = []

    if documents:
        document_text = "\n\n".join(
            f"Document: {doc['filename']}\n{doc['content']}"
            for doc in documents
        )
        contents.append(
            "The user uploaded these documents. Use them when relevant:\n"
            + document_text
        )

    for message in history:
        contents.append(
            types.Content(
                role="user" if message["role"] == "user" else "model",
                parts=[types.Part.from_text(text=message["content"])]
            )
        )

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=PERSONALITY
            )
        )

        answer = response.text or "Sorry, I couldn't generate a response."

    except Exception:
        logger.exception("Gemini API request failed")
        raise HTTPException(
            status_code=502,
            detail="Nova couldn't reach the AI service. Check the terminal for details."
        )

    with get_db() as db:
        db.execute(
            "INSERT INTO messages (conversation_id, role, content) "
            "VALUES (?, ?, ?)",
            (request.conversation_id, "assistant", answer)
        )

    return {"reply": answer}


@app.get("/api/health")
async def health():
    return {"status": "Nova is running"}
