from contextlib import contextmanager
import json
import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple
from uuid import uuid4

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
AI_TEST_PROMPT = "What is 2+2?"
STATIC_DIR = BASE_DIR / "static"
DB_PATH = Path(os.getenv("KANBAN_DB", BASE_DIR / "data" / "kanban.db"))
logger = logging.getLogger(__name__)

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Project Management MVP Backend",
    version="0.1.0",
    description="FastAPI service serving static assets plus the Kanban CRUD APIs.",
)


def _now_iso() -> str:
    return datetime.utcnow().isoformat()


@contextmanager
def get_db_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.commit()
        conn.close()


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS boards (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS columns (
            id TEXT PRIMARY KEY,
            board_id TEXT NOT NULL REFERENCES boards(id),
            title TEXT NOT NULL,
            position INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cards (
            id TEXT PRIMARY KEY,
            column_id TEXT NOT NULL REFERENCES columns(id),
            title TEXT NOT NULL,
            details TEXT NOT NULL,
            position INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_conversations (
            id TEXT PRIMARY KEY,
            board_id TEXT NOT NULL REFERENCES boards(id),
            message TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_cards_column_pos ON cards(column_id, position)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_columns_board_pos ON columns(board_id, position)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ai_board_created ON ai_conversations(board_id, created_at)")


def initialize_default_data(conn: sqlite3.Connection) -> None:
    board_count = conn.execute("SELECT COUNT(*) FROM boards").fetchone()[0]
    if board_count > 0:
        return

    now = _now_iso()
    conn.execute(
        "INSERT OR IGNORE INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
        ("user-1", "user", "password", now),
    )
    conn.execute(
        "INSERT INTO boards (id, user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        ("board-1", "user-1", "Default Board", now, now),
    )

    columns = [
        ("col-backlog", "Backlog", 0),
        ("col-discovery", "Discovery", 1),
        ("col-progress", "In Progress", 2),
        ("col-review", "Review", 3),
        ("col-done", "Done", 4),
    ]

    for column_id, title, position in columns:
        conn.execute(
            "INSERT INTO columns (id, board_id, title, position) VALUES (?, ?, ?, ?)",
            (column_id, "board-1", title, position),
        )

    cards = [
        ("card-1", "col-backlog", "Align roadmap themes", "Draft quarterly themes with impact statements and metrics.", 0),
        ("card-2", "col-backlog", "Gather customer signals", "Review support tags, sales notes, and churn feedback.", 1),
        ("card-3", "col-discovery", "Prototype analytics view", "Sketch initial dashboard layout and key drill-downs.", 0),
        ("card-4", "col-progress", "Refine status language", "Standardize column labels and tone across the board.", 0),
        ("card-5", "col-progress", "Design card layout", "Add hierarchy and spacing for scanning dense lists.", 1),
        ("card-6", "col-review", "QA micro-interactions", "Verify hover, focus, and loading states.", 0),
        ("card-7", "col-done", "Ship marketing page", "Final copy approved and asset pack delivered.", 0),
        ("card-8", "col-done", "Close onboarding sprint", "Document release notes and share internally.", 1),
    ]

    for card_id, column_id, title, details, position in cards:
        conn.execute(
            """
            INSERT INTO cards (id, column_id, title, details, position, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (card_id, column_id, title, details, position, now, now),
        )


def normalize_positions(conn: sqlite3.Connection, column_id: str) -> None:
    rows = conn.execute(
        "SELECT id FROM cards WHERE column_id = ? ORDER BY position, created_at", (column_id,)
    ).fetchall()
    for index, row in enumerate(rows):
        conn.execute("UPDATE cards SET position = ? WHERE id = ?", (index, row["id"]))


def get_board_id(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT id FROM boards LIMIT 1").fetchone()
    if not row:
        raise HTTPException(status_code=500, detail="Board not initialized")
    return row["id"]


def build_board_response(conn: sqlite3.Connection) -> Dict:
    board_id = get_board_id(conn)
    columns = conn.execute(
        "SELECT id, title, position FROM columns WHERE board_id = ? ORDER BY position", (board_id,)
    ).fetchall()
    column_payloads: List[Dict] = []
    for column in columns:
        cards = conn.execute(
            """
            SELECT id, title, details, position
            FROM cards
            WHERE column_id = ?
            ORDER BY position
            """,
            (column["id"],),
        ).fetchall()
        column_payloads.append(
            {
                "id": column["id"],
                "title": column["title"],
                "position": column["position"],
                "cards": [
                    {
                        "id": card["id"],
                        "title": card["title"],
                        "details": card["details"],
                        "position": card["position"],
                    }
                    for card in cards
                ],
            }
        )
    return {"id": board_id, "columns": column_payloads}


async def _call_openrouter(payload: Dict[str, Any]) -> Dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(OPENROUTER_URL, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()


def _log_ai_conversation(conn: sqlite3.Connection, board_id: str, role: str, message: str) -> None:
    conn.execute(
        "INSERT INTO ai_conversations (id, board_id, message, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (str(uuid4()), board_id, message, role, _now_iso()),
    )


def _load_conversation_history(conn: sqlite3.Connection, board_id: str) -> List[Dict[str, str]]:
    rows = conn.execute(
        "SELECT role, message FROM ai_conversations WHERE board_id = ? ORDER BY created_at",
        (board_id,),
    ).fetchall()
    return [{"role": row["role"], "content": row["message"]} for row in rows]


def _build_structured_openrouter_payload(
    board: Dict[str, Any],
    history: List[Dict[str, str]],
    prompt: str,
    board_override: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    system_message = {
        "role": "system",
        "content": (
            "You are a structured Kanban assistant. Always reply with JSON containing `text` plus "
            "`kanban_updates` (optional). `kanban_updates` supports `cards` and `columns` lists where each "
            "entry includes an `id` plus any fields to change."
        ),
    }
    board_snapshot = board_override or board
    user_content = json.dumps(
        {
            "prompt": prompt,
            "board_state": board_snapshot,
        },
        indent=2,
    )
    messages = [system_message] + history + [{"role": "user", "content": user_content}]
    return {"model": "openai/gpt-oss-120b", "messages": messages, "temperature": 0.2}


def _extract_json_payload(text: str) -> Optional[Dict[str, Any]]:
    trimmed = text.strip()
    if not trimmed:
        return None
    start = trimmed.find("{")
    end = trimmed.rfind("}")
    if start == -1 or end == -1 or end < start:
        return None
    candidate = trimmed[start : end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _parse_structured_response(content: str) -> Tuple[str, Dict[str, Any]]:
    json_payload = _extract_json_payload(content)
    if json_payload:
        text = str(json_payload.get("text") or json_payload.get("response_text") or content.strip())
        updates = json_payload.get("kanban_updates") or {}
    else:
        text = content.strip()
        updates = {}
    return text, updates


def _apply_kanban_updates(conn: sqlite3.Connection, updates: Dict[str, Any]) -> List[Dict[str, str]]:
    applied: List[Dict[str, str]] = []
    for card_spec in updates.get("cards", []):
        card_id = _apply_card_update(conn, card_spec)
        if card_id:
            applied.append({"type": "card", "id": card_id})
    for column_spec in updates.get("columns", []):
        column_id = _apply_column_update(conn, column_spec)
        if column_id:
            applied.append({"type": "column", "id": column_id})
    return applied


def _apply_card_update(conn: sqlite3.Connection, spec: Dict[str, Any]) -> Optional[str]:
    card_id = spec.get("id")
    if not card_id:
        logger.warning("Structured update skipped because card id is missing")
        return None
    row = conn.execute("SELECT column_id FROM cards WHERE id = ?", (card_id,)).fetchone()
    if not row:
        logger.warning("Structured update referenced unknown card %s", card_id)
        return None
    updates: List[str] = []
    params: List[Any] = []
    for field in ("title", "details", "column_id", "position"):
        if field in spec and spec[field] is not None:
            updates.append(f"{field} = ?")
            params.append(spec[field])
    if not updates:
        return None
    now = _now_iso()
    updates.append("updated_at = ?")
    params.append(now)
    params.append(card_id)
    conn.execute(f"UPDATE cards SET {', '.join(updates)} WHERE id = ?", tuple(params))
    target_column = spec.get("column_id") or row["column_id"]
    normalize_positions(conn, target_column)
    if spec.get("column_id") and spec["column_id"] != row["column_id"]:
        normalize_positions(conn, row["column_id"])
    return card_id


def _apply_column_update(conn: sqlite3.Connection, spec: Dict[str, Any]) -> Optional[str]:
    column_id = spec.get("id")
    if not column_id:
        logger.warning("Structured update skipped because column id is missing")
        return None
    row = conn.execute("SELECT id FROM columns WHERE id = ?", (column_id,)).fetchone()
    if not row:
        logger.warning("Structured update referenced unknown column %s", column_id)
        return None
    updates: List[str] = []
    params: List[Any] = []
    for field in ("title", "position"):
        if field in spec and spec[field] is not None:
            updates.append(f"{field} = ?")
            params.append(spec[field])
    if not updates:
        return None
    params.append(column_id)
    conn.execute(f"UPDATE columns SET {', '.join(updates)} WHERE id = ?", tuple(params))
    return column_id


@app.on_event("startup")
def on_startup():
    with get_db_connection() as conn:
        ensure_schema(conn)
        initialize_default_data(conn)


class CardCreate(BaseModel):
    column_id: str
    title: str
    details: Optional[str] = "No details yet."


class CardUpdate(BaseModel):
    title: Optional[str] = None
    details: Optional[str] = None
    column_id: Optional[str] = None
    position: Optional[int] = None


class ColumnUpdate(BaseModel):
    title: Optional[str] = None
    position: Optional[int] = None


class AIKanbanCard(BaseModel):
    id: str
    title: str
    details: str
    position: int


class AIKanbanColumn(BaseModel):
    id: str
    title: str
    position: int
    cards: List[AIKanbanCard]


class AIKanbanBoard(BaseModel):
    id: str
    columns: List[AIKanbanColumn]


class StructuredAIRequest(BaseModel):
    prompt: str
    board_state: Optional[AIKanbanBoard] = None


@app.get("/hello")
async def hello():
    """Simple API route to verify the service is running."""
    return {"message": "Hello from the Project Management backend"}


@app.get("/kanban")
def read_board():
    with get_db_connection() as conn:
        return build_board_response(conn)


@app.post("/kanban/cards")
def create_card(payload: CardCreate):
    now = _now_iso()
    with get_db_connection() as conn:
        column = conn.execute(
            "SELECT id FROM columns WHERE id = ?", (payload.column_id,)
        ).fetchone()
        if not column:
            raise HTTPException(status_code=404, detail="Column not found")
        max_position = conn.execute(
            "SELECT MAX(position) FROM cards WHERE column_id = ?", (payload.column_id,)
        ).fetchone()[0]
        position = (max_position or 0) + 1
        card_id = f"{payload.title.lower().replace(' ', '-')}-{int(datetime.utcnow().timestamp())}"
        conn.execute(
            """
            INSERT INTO cards (id, column_id, title, details, position, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                card_id,
                payload.column_id,
                payload.title,
                payload.details or "No details yet.",
                position,
                now,
                now,
            ),
        )
        normalize_positions(conn, payload.column_id)
        return build_board_response(conn)


@app.patch("/kanban/cards/{card_id}")
def update_card(card_id: str, payload: CardUpdate):
    now = _now_iso()
    with get_db_connection() as conn:
        card = conn.execute("SELECT column_id FROM cards WHERE id = ?", (card_id,)).fetchone()
        if not card:
            raise HTTPException(status_code=404, detail="Card not found")
        updates = []
        params: List = []
        if payload.title:
            updates.append("title = ?")
            params.append(payload.title)
        if payload.details:
            updates.append("details = ?")
            params.append(payload.details)
        if payload.column_id:
            column_check = conn.execute(
                "SELECT id FROM columns WHERE id = ?", (payload.column_id,)
            ).fetchone()
            if not column_check:
                raise HTTPException(status_code=404, detail="Target column not found")
            updates.append("column_id = ?")
            params.append(payload.column_id)
        if payload.position is not None:
            updates.append("position = ?")
            params.append(payload.position)
        if not updates:
            return build_board_response(conn)
        updates.append("updated_at = ?")
        params.append(now)
        params.append(card_id)
        conn.execute(f"UPDATE cards SET {', '.join(updates)} WHERE id = ?", tuple(params))
        normalize_positions(conn, payload.column_id or card["column_id"])
        if payload.column_id and payload.column_id != card["column_id"]:
            normalize_positions(conn, card["column_id"])
        return build_board_response(conn)


@app.delete("/kanban/cards/{card_id}", status_code=204)
def delete_card(card_id: str):
    with get_db_connection() as conn:
        card = conn.execute("SELECT column_id FROM cards WHERE id = ?", (card_id,)).fetchone()
        if not card:
            raise HTTPException(status_code=404, detail="Card not found")
        conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
        normalize_positions(conn, card["column_id"])


@app.patch("/kanban/columns/{column_id}")
def update_column(column_id: str, payload: ColumnUpdate):
    with get_db_connection() as conn:
        column = conn.execute("SELECT id FROM columns WHERE id = ?", (column_id,)).fetchone()
        if not column:
            raise HTTPException(status_code=404, detail="Column not found")
        updates = []
        params: List = []
        if payload.title:
            updates.append("title = ?")
            params.append(payload.title)
        if payload.position is not None:
            updates.append("position = ?")
            params.append(payload.position)
        if not updates:
            return build_board_response(conn)
        params.append(column_id)
        conn.execute(f"UPDATE columns SET {', '.join(updates)} WHERE id = ?", tuple(params))
        return build_board_response(conn)


with get_db_connection() as conn:
    ensure_schema(conn)
    initialize_default_data(conn)


@app.get("/ai/test")
async def ai_test():
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=500, detail="OpenRouter API key is not configured")
    payload = {
        "model": "openai/gpt-oss-120b",
        "messages": [{"role": "user", "content": AI_TEST_PROMPT}],
        "temperature": 0,
    }
    try:
        response_data = await _call_openrouter(payload)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="OpenRouter rejected the request") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Failed to reach OpenRouter") from exc

    choices = response_data.get("choices") or []
    answer = None
    if choices:
        message = choices[0].get("message")
        if isinstance(message, dict):
            content = message.get("content")
            if isinstance(content, str):
                answer = content.strip()

    return {
        "query": AI_TEST_PROMPT,
        "answer": answer,
        "openrouter_response": response_data,
    }


@app.post("/ai/structured")
async def ai_structured(payload: StructuredAIRequest):
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=500, detail="OpenRouter API key is not configured")

    with get_db_connection() as conn:
        board = build_board_response(conn)
        board_id = board["id"]
        conversation_history = _load_conversation_history(conn, board_id)
        _log_ai_conversation(conn, board_id, "user", payload.prompt)

    request_payload = _build_structured_openrouter_payload(
        board,
        conversation_history,
        payload.prompt,
        payload.board_state.dict() if payload.board_state else None,
    )

    try:
        response_data = await _call_openrouter(request_payload)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="OpenRouter rejected the request") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Failed to reach OpenRouter") from exc

    choices = response_data.get("choices") or []
    if not choices:
        raise HTTPException(status_code=502, detail="OpenRouter returned no choices")

    ai_message = choices[0].get("message")
    answer_content = ""
    if isinstance(ai_message, dict):
        content = ai_message.get("content")
        if isinstance(content, str):
            answer_content = content
    response_text, updates = _parse_structured_response(answer_content)

    applied_updates: List[Dict[str, str]] = []
    with get_db_connection() as conn:
        if updates:
            applied_updates = _apply_kanban_updates(conn, updates)
            if applied_updates:
                logger.info("Structured AI applied %d updates", len(applied_updates))
        _log_ai_conversation(conn, board_id, "assistant", response_text)
        updated_board = build_board_response(conn)

    return {
        "query": payload.prompt,
        "response_text": response_text,
        "kanban_updates": updates,
        "applied_updates": applied_updates,
        "board": updated_board,
        "openrouter_response": response_data,
    }


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
