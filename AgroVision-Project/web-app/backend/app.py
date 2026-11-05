"""
AgroVision AI — backend (single file).

Everything lives here: auth, the RAG knowledge base, and the AI/voice
pipeline, combined into one Flask app.

Endpoints:
  POST /api/auth/signup         {"name", "contact", "password"} where contact
                                 is an email or a phone number -> sends a
                                 6-digit OTP by email or SMS and returns
                                 {"message", "channel", "contact", "masked"}.
                                 Set AUTH_DEV_MODE=1 to get {"dev_otp"} back
                                 when no SMTP/SMS provider is configured.
  POST /api/auth/signup/verify  {"contact", "otp"} -> creates the account
                                 -> {"token": ..., "user": {...}}
  POST /api/auth/signup/resend  {"contact"} -> re-sends the OTP
  POST /api/auth/signin         {"contact", "password"} -> {"token", "user"}
  POST /api/ask     Farmer question -> retrieves relevant chunks from the
                     ICAR/FAO knowledge base (backend/data/*.md) -> Gemini
                     answers grounded in that context -> returns
                     {"english": ..., "kannada": ..., "sources": [...]}
  POST /api/diagnose  Photo -> local crop classifier -> crop-specific
                     disease model -> grounded English+Kannada explanation
  POST /api/speak    Kannada text -> gTTS -> mp3 (used right after /api/ask)
  POST /api/tts      English text -> translate to Kannada -> gTTS -> mp3
                     (used by the "paste a report" tab)
  GET  /api/health   Healthcheck, reports Gemini + RAG readiness

Setup:
    pip install -r requirements.txt
    Set GEMINI_API_KEY in backend/.env (copy from .env.example)

First run downloads a small embedding model for the RAG step (needs
internet once, then it's cached locally) and ingests everything in
backend/data/*.md into a local ChromaDB store at backend/chroma_db/.

Run with run_backend.ps1, or manually: python app.py
"""

import base64
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
import time
import urllib.parse
from pathlib import Path

import chromadb
import requests
from deep_translator import GoogleTranslator
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from google import genai
from google.genai import types
from gtts import gTTS
from werkzeug.security import check_password_hash, generate_password_hash

import otp_delivery
import student_service
import agrovision_service

load_dotenv()

app = Flask(__name__)
CORS(app, expose_headers=["X-Kannada-Text"])

BASE_DIR = Path(__file__).parent
MAX_CHARS = 2000
GEMINI_MODEL = "gemini-3.6-flash"

# Local AgroVision models are served directly when present. The old
# external vision endpoint remains a fallback for installations without
# those weights.
VISION_API_URL = os.environ.get("VISION_API_URL", "http://127.0.0.1:8000/predict")
VISION_SUPPORTED_CROPS = ["tomato", "potato", "corn", "apple", "grape"]


# ============================================================
# Auth — SQLite-backed, hashed passwords, opaque session tokens
# ============================================================

DB_PATH = Path(os.environ.get("AUTH_DB_PATH") or BASE_DIR / "agrovision.db")


class AuthError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [row["name"] for row in conn.execute(f"PRAGMA table_info({table})")]


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE,
            phone TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    if "phone" not in _columns(conn, "users"):
        conn.execute("BEGIN")
        conn.execute(
            """
            CREATE TABLE users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE,
                phone TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            "INSERT INTO users_new (id, name, email, password_hash, created_at) "
            "SELECT id, name, email, password_hash, created_at FROM users"
        )
        conn.execute("DROP TABLE users")
        conn.execute("ALTER TABLE users_new RENAME TO users")
        conn.commit()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """
    )
    pending_cols = _columns(conn, "pending_signups")
    if pending_cols and "contact" not in pending_cols:
        conn.execute("DROP TABLE pending_signups")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pending_signups (
            contact TEXT PRIMARY KEY,
            channel TEXT NOT NULL,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            otp_hash TEXT NOT NULL,
            otp_expires_at REAL NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            last_sent_at REAL NOT NULL DEFAULT 0,
            window_start REAL NOT NULL DEFAULT 0,
            send_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS login_attempts (
            contact TEXT PRIMARY KEY,
            failures INTEGER NOT NULL DEFAULT 0,
            locked_until REAL NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


def _issue_token(conn: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_hex(32)
    conn.execute(
        "INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id)
    )
    conn.commit()
    return token


def _user_public(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "name": row["name"], "email": row["email"], "phone": row["phone"]}


OTP_TTL_SECONDS = otp_delivery.OTP_TTL_MINUTES * 60
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 30
OTP_MAX_SENDS_PER_HOUR = 5
LOGIN_MAX_FAILURES = 5
LOGIN_LOCK_SECONDS = 15 * 60
OTP_RE = re.compile(r"^\d{6}$")
DUMMY_PASSWORD_HASH = generate_password_hash("not-a-real-password")

_auth_secret_cache: bytes | None = None


def _auth_secret() -> bytes:
    global _auth_secret_cache
    if _auth_secret_cache is None:
        env = os.environ.get("AUTH_SECRET", "").strip()
        if env:
            _auth_secret_cache = env.encode()
        else:
            path = BASE_DIR / ".auth_secret"
            if not path.exists():
                path.write_text(secrets.token_hex(32))
                try:
                    path.chmod(0o600)
                except OSError:
                    pass
            _auth_secret_cache = path.read_text().strip().encode()
    return _auth_secret_cache


def _otp_hash(contact: str, otp: str) -> str:
    return hmac.new(_auth_secret(), f"{contact}:{otp}".encode(), hashlib.sha256).hexdigest()


def _contact(raw: str) -> tuple[str, str]:
    try:
        return otp_delivery.normalize_contact(raw)
    except otp_delivery.ContactError as exc:
        raise AuthError(str(exc)) from exc


def _find_user(conn: sqlite3.Connection, channel: str, contact: str):
    column = "email" if channel == "email" else "phone"
    return conn.execute(f"SELECT * FROM users WHERE {column} = ?", (contact,)).fetchone()


def _label(channel: str) -> str:
    return "email" if channel == "email" else "phone number"


def _throttle(pending) -> tuple[float, int]:
    """Returns (window_start, send_count) after checking cooldown and the
    hourly cap for a contact that already has a pending signup."""
    now = time.time()
    if not pending:
        return now, 0
    wait = OTP_RESEND_COOLDOWN_SECONDS - (now - pending["last_sent_at"])
    if wait > 0:
        raise AuthError(f"Please wait {int(wait) + 1} seconds before requesting another code.", 429)
    window_start, count = pending["window_start"], pending["send_count"]
    if now - window_start > 3600:
        window_start, count = now, 0
    if count >= OTP_MAX_SENDS_PER_HOUR:
        raise AuthError("Too many codes requested. Try again in an hour.", 429)
    return window_start, count


def _deliver_or_raise(channel: str, contact: str, otp: str) -> dict:
    try:
        sent = otp_delivery.deliver(channel, contact, otp)
    except otp_delivery.DeliveryNotConfigured as exc:
        raise AuthError(
            f"Sending codes by {_label(channel)} isn't set up on this server yet. Try the other option.", 503
        ) from exc
    except otp_delivery.DeliveryFailed as exc:
        print(f"[OTP DELIVERY FAILED] {channel}: {type(exc).__name__}")
        raise AuthError("We couldn't send the code right now. Please try again in a minute.", 502) from exc
    extra = {} if sent else {"dev_otp": otp}
    return extra


def _otp_response(channel: str, contact: str, extra: dict, fresh: bool = True) -> dict:
    masked = otp_delivery.mask_contact(channel, contact)
    message = f"We sent a 6-digit code to {masked}." if fresh else f"We sent a new 6-digit code to {masked}."
    return {"message": message, "channel": channel, "contact": contact, "masked": masked, **extra}


def request_signup_otp(name: str, contact_raw: str, password: str) -> dict:
    """Step 1 of signup: validates the details, generates a 6-digit OTP,
    stores only its HMAC (never the code), and sends it by email or SMS
    depending on what the person typed. The account is created only after
    the code is verified."""
    name = (name or "").strip()
    channel, contact = _contact(contact_raw)

    if not name:
        raise AuthError("Name is required.")
    if len(password or "") < 8:
        raise AuthError("Password must be at least 8 characters.")

    conn = get_db()
    try:
        if _find_user(conn, channel, contact):
            raise AuthError(f"An account with that {_label(channel)} already exists.", 409)

        pending = conn.execute("SELECT * FROM pending_signups WHERE contact = ?", (contact,)).fetchone()
        window_start, count = _throttle(pending)

        otp = f"{secrets.randbelow(1_000_000):06d}"
        now = time.time()
        conn.execute(
            """
            INSERT INTO pending_signups
                (contact, channel, name, password_hash, otp_hash, otp_expires_at,
                 attempts, last_sent_at, window_start, send_count)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
            ON CONFLICT(contact) DO UPDATE SET
                channel=excluded.channel,
                name=excluded.name,
                password_hash=excluded.password_hash,
                otp_hash=excluded.otp_hash,
                otp_expires_at=excluded.otp_expires_at,
                attempts=0,
                last_sent_at=excluded.last_sent_at,
                window_start=excluded.window_start,
                send_count=excluded.send_count
            """,
            (contact, channel, name, generate_password_hash(password), _otp_hash(contact, otp),
             now + OTP_TTL_SECONDS, now, window_start, count + 1),
        )
        conn.commit()
    finally:
        conn.close()

    extra = _deliver_or_raise(channel, contact, otp)
    return _otp_response(channel, contact, extra)


def resend_signup_otp(contact_raw: str) -> dict:
    channel, contact = _contact(contact_raw)
    conn = get_db()
    try:
        pending = conn.execute("SELECT * FROM pending_signups WHERE contact = ?", (contact,)).fetchone()
        if not pending:
            raise AuthError("No pending signup for that contact. Start again.", 404)
        window_start, count = _throttle(pending)

        otp = f"{secrets.randbelow(1_000_000):06d}"
        now = time.time()
        conn.execute(
            "UPDATE pending_signups SET otp_hash = ?, otp_expires_at = ?, attempts = 0, "
            "last_sent_at = ?, window_start = ?, send_count = ? WHERE contact = ?",
            (_otp_hash(contact, otp), now + OTP_TTL_SECONDS, now, window_start, count + 1, contact),
        )
        conn.commit()
    finally:
        conn.close()

    extra = _deliver_or_raise(channel, contact, otp)
    return _otp_response(channel, contact, extra, fresh=False)


def verify_signup_otp(contact_raw: str, otp: str) -> dict:
    """Step 2 of signup: checks the code, and only now creates the real
    user row + session token."""
    channel, contact = _contact(contact_raw)
    otp = (otp or "").strip()
    if not OTP_RE.match(otp):
        raise AuthError("Enter the 6-digit code.")

    conn = get_db()
    try:
        pending = conn.execute("SELECT * FROM pending_signups WHERE contact = ?", (contact,)).fetchone()
        if not pending:
            raise AuthError("No pending signup for that contact. Start again.", 404)

        if time.time() > pending["otp_expires_at"]:
            conn.execute("DELETE FROM pending_signups WHERE contact = ?", (contact,))
            conn.commit()
            raise AuthError("That code expired. Request a new one.", 410)

        counted = conn.execute(
            "UPDATE pending_signups SET attempts = attempts + 1 WHERE contact = ? AND attempts < ?",
            (contact, OTP_MAX_ATTEMPTS),
        )
        conn.commit()
        if counted.rowcount == 0:
            conn.execute("DELETE FROM pending_signups WHERE contact = ?", (contact,))
            conn.commit()
            raise AuthError("Too many incorrect attempts. Start again.", 429)

        if not hmac.compare_digest(_otp_hash(contact, otp), pending["otp_hash"]):
            raise AuthError("Incorrect code.", 401)

        if _find_user(conn, channel, contact):
            conn.execute("DELETE FROM pending_signups WHERE contact = ?", (contact,))
            conn.commit()
            raise AuthError(f"An account with that {_label(channel)} already exists.", 409)

        column = "email" if channel == "email" else "phone"
        cursor = conn.execute(
            f"INSERT INTO users (name, {column}, password_hash) VALUES (?, ?, ?)",
            (pending["name"], contact, pending["password_hash"]),
        )
        conn.execute("DELETE FROM pending_signups WHERE contact = ?", (contact,))
        conn.commit()

        user_row = conn.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
        token = _issue_token(conn, user_row["id"])
        return {"token": token, "user": _user_public(user_row)}
    finally:
        conn.close()


def sign_in(contact_raw: str, password: str) -> dict:
    channel, contact = _contact(contact_raw)
    now = time.time()

    conn = get_db()
    try:
        attempt = conn.execute("SELECT * FROM login_attempts WHERE contact = ?", (contact,)).fetchone()
        if attempt and attempt["locked_until"] > now:
            minutes = int((attempt["locked_until"] - now) // 60) + 1
            raise AuthError(f"Too many failed attempts. Try again in {minutes} minutes.", 429)

        user_row = _find_user(conn, channel, contact)
        hash_to_check = user_row["password_hash"] if user_row else DUMMY_PASSWORD_HASH
        valid = check_password_hash(hash_to_check, password or "") and user_row is not None

        if not valid:
            failures = (attempt["failures"] if attempt else 0) + 1
            locked_until = now + LOGIN_LOCK_SECONDS if failures >= LOGIN_MAX_FAILURES else 0
            if locked_until:
                failures = 0
            conn.execute(
                "INSERT INTO login_attempts (contact, failures, locked_until) VALUES (?, ?, ?) "
                "ON CONFLICT(contact) DO UPDATE SET failures = excluded.failures, locked_until = excluded.locked_until",
                (contact, failures, locked_until),
            )
            conn.commit()
            raise AuthError("Incorrect email, phone number or password.", 401)

        conn.execute("DELETE FROM login_attempts WHERE contact = ?", (contact,))
        token = _issue_token(conn, user_row["id"])
        return {"token": token, "user": _user_public(user_row)}
    finally:
        conn.close()


init_db()


# ============================================================
# RAG — ChromaDB knowledge base, grounded in backend/data/*.md
# ============================================================

CHROMA_DIR = BASE_DIR / "chroma_db"
DATA_DIR = BASE_DIR / "data"
COLLECTION_NAME = "agrovision_docs"
DISEASE_ADVICE_PATH = BASE_DIR / "data" / "disease_advice.json"
_disease_advice = None

_chroma_client = None
_collection = None


def chunk_markdown(text: str) -> list[str]:
    """Split a markdown doc at each ## or ### heading, keeping the
    heading with its content — one semantic chunk per section, so
    e.g. each disease/pest entry retrieves as a complete answer."""
    parts = re.split(r"\n(?=#{2,3}\s)", text)
    return [p.strip() for p in parts if len(p.strip()) > 40]


def infer_crop(filename: str) -> str:
    stem = filename.lower()
    if "tomato" in stem:
        return "tomato"
    if "apple" in stem:
        return "apple"
    if "potato" in stem:
        return "potato"
    if "corn" in stem or "maize" in stem:
        return "corn"
    if "chilli" in stem or "chili" in stem:
        return "chilli"
    return "general"


def _advice_document(disease_key: str, advice: dict) -> tuple[str, str]:
    """Build searchable text and crop metadata for one curated remedy."""
    crop = infer_crop(disease_key)
    title = advice.get("display_name") or disease_key.replace("_", " ")
    sections = [
        f"Disease: {title}",
        f"Crop: {advice.get('crop') or crop}",
        f"Aliases: {', '.join(advice.get('aliases', []))}",
    ]
    for label, field in (
        ("Symptoms", "symptoms"),
        ("Treatment", "treatment_steps"),
        ("Products", "products"),
        ("Prevention", "prevention"),
        ("Organic options", "organic_options"),
        ("Safety", "safety"),
        ("Similar diseases", "similar_to"),
    ):
        values = advice.get(field, [])
        if values:
            if field == "treatment_steps":
                text = "; ".join(
                    item["text"] for item in values if item.get("text")
                )
            elif field == "products":
                text = "; ".join(
                    ", ".join(
                        value
                        for value in (
                            item.get("name"),
                            item.get("active_ingredient"),
                            item.get("type"),
                            item.get("group"),
                            item.get("dose"),
                        )
                        if value
                    )
                    for item in values
                    if item.get("name")
                )
            else:
                text = "; ".join(str(item) for item in values)
            if text:
                sections.append(f"{label}: {text}")
    for label, field in (
        ("Best time to spray", "best_time_to_spray"),
        ("Consult an expert if", "consult_expert_if"),
        ("Pesticide label guidance", "label_note"),
    ):
        if advice.get(field):
            sections.append(f"{label}: {advice[field]}")
    return "\n".join(sections), crop


def get_collection():
    global _chroma_client, _collection
    if _collection is None:
        _chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        _collection = _chroma_client.get_or_create_collection(COLLECTION_NAME)
    ingest_documents(_collection)
    return _collection


def ingest_documents(collection) -> int:
    """Synchronize Markdown references and curated remedies into ChromaDB."""
    ids, docs, metadatas = [], [], []
    manifest = hashlib.sha256()
    paths = sorted(DATA_DIR.glob("*.md")) if DATA_DIR.exists() else []
    for path in paths:
        if path.name.lower() == "readme.md":
            continue
        text = path.read_text(encoding="utf-8")
        manifest.update(path.name.encode("utf-8"))
        manifest.update(b"\0")
        manifest.update(text.encode("utf-8"))
        manifest.update(b"\0")
        crop = infer_crop(path.stem)
        for i, chunk in enumerate(chunk_markdown(text)):
            ids.append(f"{path.stem}-{i}")
            docs.append(chunk)
            metadatas.append({"source": path.name, "crop": crop, "kind": "reference"})

    advice_path = DISEASE_ADVICE_PATH
    if advice_path.is_file():
        advice_text = advice_path.read_text(encoding="utf-8")
        manifest.update(advice_path.name.encode("utf-8"))
        manifest.update(b"\0")
        manifest.update(advice_text.encode("utf-8"))
        manifest.update(b"\0")
        advice_entries = json.loads(advice_text)
        if not isinstance(advice_entries, dict):
            raise ValueError(f"{advice_path} must contain a JSON object.")
        for disease_key, advice in advice_entries.items():
            document, crop = _advice_document(disease_key, advice)
            advice_id = re.sub(r"[^a-z0-9]+", "-", disease_key.lower()).strip("-")
            ids.append(f"disease-advice-{advice_id}")
            docs.append(document)
            metadatas.append(
                {
                    "source": advice_path.name,
                    "crop": crop,
                    "kind": "disease_advice",
                    "disease_key": disease_key,
                }
            )

    source_manifest = manifest.hexdigest()
    current_count = collection.count()
    stored_manifest = (collection.metadata or {}).get("source_manifest")
    if stored_manifest != source_manifest or (current_count == 0 and docs):
        if current_count:
            existing_ids = collection.get(include=[])["ids"]
            if existing_ids:
                collection.delete(ids=existing_ids)
        if docs:
            collection.add(ids=ids, documents=docs, metadatas=metadatas)
        metadata = dict(collection.metadata or {})
        metadata["source_manifest"] = source_manifest
        collection.modify(metadata=metadata)

    return len(docs)


def retrieve_context(query: str, n_results: int = 4) -> tuple[str, list[str]]:
    """Returns (context_text, source_filenames) for the chunks most
    relevant to the farmer's question."""
    collection = get_collection()
    if collection.count() == 0:
        return "", []

    results = collection.query(
        query_texts=[query], n_results=min(n_results, collection.count())
    )
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    sources = sorted({m.get("source", "") for m in metas if m.get("source")})
    context = "\n\n---\n\n".join(docs)
    return context, sources


# ============================================================
# Gemini — the agronomist persona, grounded by RAG context
# ============================================================

_gemini_client = None


def get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add it to a .env file in the "
                "backend folder or set it as an environment variable."
            )
        _gemini_client = genai.Client(api_key=api_key)
    return _gemini_client


AGRONOMIST_SYSTEM_PROMPT = """You are AgroVision AI, an agronomy assistant \
for farmers in Karnataka, India. A farmer will ask you a short question \
about crops, soil, pests, disease, or fertilizer, in plain everyday \
language.

You may be given "Reference material" retrieved from ICAR/FAO agronomy \
documents. If it's relevant to the question, ground your answer in it and \
prefer its specific product names, dosages, and practices over generic \
knowledge. If the reference material is missing or not relevant, answer \
from general agronomy knowledge instead, and don't mention the reference \
material at all.

Answer in a clear, structured format with these exact sections in both \
languages: Summary, Immediate actions, Prevention, and Safety note. Put \
each action on its own numbered line (1., 2., 3.). Keep the answer concise \
and practical, like an extension officer speaking in the field. Prefer \
low-cost, locally available remedies common in Karnataka farming. Include \
specific dosages only when supported by the reference material, and tell \
the farmer to follow the product label for pesticides. If the question is \
unsafe, unrelated to agriculture, or you genuinely don't know, say so \
briefly and honestly rather than guessing.

Respond ONLY as JSON matching this shape, no markdown fences:
{"english": "<your answer in English>", "kannada": "<the same answer, \
translated into natural, farmer-friendly Kannada>"}"""


class AgronomistError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.message = message
        self.status = status


def _friendly_ai_error(exc: Exception) -> str:
    message = str(exc)
    if "429" in message or "RESOURCE_EXHAUSTED" in message or "quota" in message.lower():
        return (
            "The diagnosis succeeded, but the AI explanation quota is temporarily "
            "exhausted. The diagnosis and annotated image are still available. "
            "Please try again after the quota resets or use a billed Gemini plan."
        )
    return f"AgroVision AI is unavailable: {message}"


def generate_grounded_answer(question: str, use_rag: bool = True) -> dict:
    """Shared by /api/ask and /api/diagnose: retrieves RAG context for
    the question, asks Gemini, returns {"english", "kannada", "sources"}.
    Raises AgronomistError on any failure so callers can turn it into
    the right HTTP response for their own endpoint."""
    try:
        client = get_gemini_client()
    except RuntimeError as exc:
        raise AgronomistError(str(exc), 500) from exc

    try:
        context, sources = retrieve_context(question) if use_rag else ("", [])
    except Exception:  # noqa: BLE001
        # RAG is best-effort — if the vector store has a problem,
        # fall back to an ungrounded answer rather than failing outright.
        context, sources = "", []

    prompt = (
        f"Reference material:\n{context}\n\nFarmer's question: {question}"
        if context
        else question
    )

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=AGRONOMIST_SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.4,
            ),
        )
    except Exception as exc:  # noqa: BLE001
        raise AgronomistError(_friendly_ai_error(exc)) from exc

    try:
        parsed = json.loads(response.text)
        english = (parsed.get("english") or "").strip()
        kannada = (parsed.get("kannada") or "").strip()
    except (ValueError, AttributeError, TypeError) as exc:
        raise AgronomistError("AgroVision AI returned an unreadable answer.") from exc

    if not english or not kannada:
        raise AgronomistError("AgroVision AI returned an incomplete answer.")

    return {"english": english, "kannada": kannada, "sources": sources}


# ============================================================
# Routes — auth
# ============================================================


def _contact_field(data: dict) -> str:
    return data.get("contact") or data.get("email") or ""


@app.post("/api/auth/signup")
def auth_signup():
    """Step 1: validate + send an OTP by email or SMS. Does NOT create the account yet."""
    data = request.get_json(silent=True) or {}
    try:
        result = request_signup_otp(data.get("name", ""), _contact_field(data), data.get("password", ""))
    except AuthError as exc:
        return jsonify({"error": exc.message}), exc.status
    return jsonify(result), 200


@app.post("/api/auth/signup/verify")
def auth_signup_verify():
    """Step 2: check the OTP, then actually create the account."""
    data = request.get_json(silent=True) or {}
    try:
        result = verify_signup_otp(_contact_field(data), data.get("otp", ""))
    except AuthError as exc:
        return jsonify({"error": exc.message}), exc.status
    return jsonify(result), 201


@app.post("/api/auth/signup/resend")
def auth_signup_resend():
    data = request.get_json(silent=True) or {}
    try:
        result = resend_signup_otp(_contact_field(data))
    except AuthError as exc:
        return jsonify({"error": exc.message}), exc.status
    return jsonify(result), 200


@app.post("/api/auth/signin")
def auth_signin():
    data = request.get_json(silent=True) or {}
    try:
        result = sign_in(_contact_field(data), data.get("password", ""))
    except AuthError as exc:
        return jsonify({"error": exc.message}), exc.status
    return jsonify(result)


# ============================================================
# Routes — AI + voice
# ============================================================


@app.post("/api/ask")
def ask():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()

    if not question:
        return jsonify({"error": "No question provided."}), 400
    if len(question) > 500:
        return jsonify({"error": "Question is too long (max 500 characters)."}), 400

    try:
        result = generate_grounded_answer(question)
    except AgronomistError as exc:
        return jsonify({"error": exc.message}), exc.status

    return jsonify(result)


def _diagnosis_to_question(payload: dict) -> str:
    """Turns a successful /predict response into a natural-language
    question for Gemini, using the *canonical* disease label (per
    docs/04_Taxonomy.md) rather than the raw disease_id."""
    crop = (payload.get("crop") or "this crop").replace("_", " ")
    disease = (payload.get("disease") or "").split("___")[-1].replace("_", " ").strip()

    if disease.lower() == "healthy":
        return f"My {crop} plant looks healthy. What should I watch for to keep it that way?"
    return f"My {crop} has {disease}, what should I do about it?"


def _curated_diagnosis_advice(payload: dict) -> dict | None:
    """Return stored treatment advice for a model class, when available."""
    global _disease_advice
    if _disease_advice is None:
        with DISEASE_ADVICE_PATH.open(encoding="utf-8") as file:
            _disease_advice = json.load(file)
        if not isinstance(_disease_advice, dict):
            raise ValueError("Disease advice file must contain a JSON object.")
        if not isinstance(_disease_advice, dict):
            raise ValueError("Disease advice file must contain a JSON object.")

    disease = payload.get("disease_id") or payload.get("disease") or ""
    normalized_disease = re.sub(r"[^a-z0-9]", "", disease.lower())
    matched = next(
        (
            (key, entry)
            for key, entry in _disease_advice.items()
            if normalized_disease
            in {
                re.sub(r"[^a-z0-9]", "", alias.lower())
                for alias in (key, *entry.get("aliases", []))
            }
        ),
        None,
    )
    if not matched:
        return None
    _, advice = matched

    lines = ["Recommended actions:"]
    lines.extend(
        f"{item.get('step', index)}. {item['text']}"
        for index, item in enumerate(advice.get("treatment_steps", []), start=1)
        if item.get("text")
    )
    products = [
        item for item in advice.get("products", []) if item.get("name")
    ]
    if products:
        lines.append("")
        lines.append("Products:")
        for item in products:
            details = [
                value
                for value in (
                    item.get("active_ingredient"),
                    item.get("type"),
                    item.get("group"),
                    item.get("dose"),
                    (
                        f"repeat every {item['interval_days']} days"
                        if item.get("interval_days") is not None
                        else None
                    ),
                    (
                        f"pre-harvest interval: {item['phi_days']} days"
                        if item.get("phi_days") is not None
                        else None
                    ),
                )
                if value
            ]
            lines.append(
                f"- {item['name']}"
                + (f": {', '.join(details)}" if details else "")
            )
    organic_options = advice.get("organic_options", [])
    if organic_options:
        lines.extend(["", "Organic options:"])
        lines.extend(f"- {item}" for item in organic_options)
    prevention = advice.get("prevention", [])
    if prevention:
        lines.extend(["", "Prevention:"])
        lines.extend(f"- {item}" for item in prevention)
    if advice.get("best_time_to_spray"):
        lines.extend(["", f"Best time to spray: {advice['best_time_to_spray']}"])
    safety = advice.get("safety", [])
    if safety:
        lines.extend(["", "Safety:"])
        lines.extend(f"- {item}" for item in safety)
    if advice.get("consult_expert_if"):
        lines.extend(["", f"Consult an expert if: {advice['consult_expert_if']}"])
    if advice.get("label_note"):
        lines.extend(["", advice["label_note"]])
    else:
        lines.extend(
            [
                "",
                "Follow the product label and confirm pesticide use with a local "
                "agriculture officer.",
            ]
        )
    return {
        "english": "\n".join(lines),
        "sources": [DISEASE_ADVICE_PATH.name],
    }


@app.post("/api/diagnose")
def diagnose():
    """Run the available local classifier pipeline, with the old external
    vision endpoint as a fallback, then explain successful diagnoses."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    image_file = request.files["image"]
    crop = (request.form.get("crop") or "").strip().lower()

    image_bytes = image_file.stream.read(agrovision_service.MAX_IMAGE_SIZE + 1)
    if not image_bytes:
        return jsonify({"error": "Uploaded image is empty."}), 400
    if len(image_bytes) > agrovision_service.MAX_IMAGE_SIZE:
        return jsonify({"error": "Photo is too large. Choose an image under 5 MB."}), 413

    if student_service.available():
        try:
            result = student_service.predict(image_bytes, crop or None)
        except Exception as exc:  # noqa: BLE001
            return jsonify({"status": "service_unavailable", "error": f"On-device model failed: {exc}"}), 500
        return _finish_diagnosis(result)

    if agrovision_service.available():
        try:
            result = agrovision_service.predict(image_bytes, crop or None)
        except Exception as exc:  # noqa: BLE001
            app.logger.exception("Local AgroVision prediction failed")
            return (
                jsonify(
                    {
                        "status": "service_unavailable",
                        "error": f"Local AgroVision models could not run: {exc}",
                    }
                ),
                500,
            )
        return _finish_diagnosis(result)

    payload = {"image": base64.b64encode(image_bytes).decode("ascii")}
    if crop in VISION_SUPPORTED_CROPS:
        payload["crop"] = crop

    try:
        vision_res = requests.post(VISION_API_URL, json=payload, timeout=30)
        vision_res.raise_for_status()
        result = vision_res.json()
    except requests.exceptions.ConnectionError:
        return (
            jsonify(
                {
                    "status": "service_unavailable",
                    "error": (
                        "The vision model service isn't running. It lives in a "
                        "separate repo (Agrovision-AI) and needs to be started "
                        f"separately — this backend expects it at {VISION_API_URL}."
                    ),
                }
            ),
            503,
        )
    except requests.exceptions.RequestException as exc:
        return jsonify({"status": "service_unavailable", "error": str(exc)}), 502
    except ValueError:
        return (
            jsonify(
                {
                    "status": "service_unavailable",
                    "error": "Vision model service returned an unreadable response.",
                }
            ),
            502,
        )

    return _finish_diagnosis(result)


def _finish_diagnosis(result: dict):
    """Statuses per docs/05_API_Contract.md: unknown_crop, unknown_disease,
    and low_confidence_recapture_needed all pass through as-is — the
    frontend shows their `message` field directly. Successful diagnoses
    use curated advice when a matching disease entry is available."""
    if result.get("status") != "success":
        return jsonify(result)

    advice_error = None
    try:
        advice = _curated_diagnosis_advice(result)
    except (OSError, ValueError, TypeError) as exc:
        app.logger.exception("Could not load curated disease advice")
        advice_error = f"Stored disease advice could not be loaded: {exc}"
    if advice:
        result.update(advice)
        return jsonify(result)

    question = _diagnosis_to_question(result)
    try:
        answer = generate_grounded_answer(question)
    except AgronomistError as exc:
        # The diagnosis itself succeeded — still return it — just flag
        # that the explanation layer failed, rather than losing the
        # diagnosis entirely.
        result["explanation_error"] = (
            f"{advice_error} {exc.message}" if advice_error else exc.message
        )
        return jsonify(result)

    result.update(answer)
    return jsonify(result)


@app.post("/api/speak")
def speak():
    """Synthesize speech from text that is already in Kannada
    (skips translation — used right after /api/ask)."""
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()

    if not text:
        return jsonify({"error": "No text provided."}), 400
    if len(text) > MAX_CHARS:
        return jsonify({"error": f"Text is too long (max {MAX_CHARS} characters)."}), 400

    try:
        audio_buffer = io.BytesIO()
        gTTS(text=text, lang="kn").write_to_fp(audio_buffer)
        audio_buffer.seek(0)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Speech synthesis failed: {exc}"}), 502

    return send_file(audio_buffer, mimetype="audio/mpeg")


@app.post("/api/tts")
def text_to_speech():
    """Translate English text to Kannada, then synthesize speech.
    Used by the 'paste a report' tab."""
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()

    if not text:
        return jsonify({"error": "No text provided."}), 400
    if len(text) > MAX_CHARS:
        return jsonify({"error": f"Text is too long (max {MAX_CHARS} characters)."}), 400

    try:
        kannada_text = GoogleTranslator(source="en", target="kn").translate(text)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Translation failed: {exc}"}), 502

    if not kannada_text:
        return jsonify({"error": "Translation returned no text."}), 502

    try:
        audio_buffer = io.BytesIO()
        gTTS(text=kannada_text, lang="kn").write_to_fp(audio_buffer)
        audio_buffer.seek(0)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Speech synthesis failed: {exc}"}), 502

    response = send_file(audio_buffer, mimetype="audio/mpeg")
    response.headers["X-Kannada-Text"] = urllib.parse.quote(kannada_text)
    return response


@app.get("/api/health")
def health():
    try:
        doc_count = get_collection().count()
        rag_ready = True
    except Exception:  # noqa: BLE001
        doc_count = 0
        rag_ready = False

    return jsonify(
        {
            "status": "ok",
            "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
            "otp_channels": otp_delivery.channels_available(),
            "vision_backend": (
                "student"
                if student_service.available()
                else "agrovision"
                if agrovision_service.available()
                else "http"
            ),
            "student_crops": student_service.supported_crops(),
            "vision_crops": (
                student_service.supported_crops()
                if student_service.available()
                else agrovision_service.supported_crops()
                if agrovision_service.available()
                else VISION_SUPPORTED_CROPS
            ),
            "rag_ready": rag_ready,
            "rag_chunk_count": doc_count,
        }
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
