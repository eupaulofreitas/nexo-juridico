from __future__ import annotations

import asyncio
import json
import os
import sqlite3
from contextlib import contextmanager
from dataclasses import astuple
from pathlib import Path
from uuid import uuid4

from .domain import Case, Conversation, ConversationMessage


class SQLiteStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS cases (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, practice_area TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                    client_name TEXT, process_number TEXT
                );
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY, case_id TEXT NOT NULL, advisor_id TEXT NOT NULL,
                    UNIQUE(case_id, advisor_id),
                    FOREIGN KEY(case_id) REFERENCES cases(id)
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, role TEXT NOT NULL,
                    content TEXT NOT NULL, created_at TEXT NOT NULL, tools_used TEXT NOT NULL,
                    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
                );
            """)

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def create(self, case: Case) -> Case:
        with self._connect() as db:
            db.execute("INSERT INTO cases VALUES (?, ?, ?, ?, ?, ?, ?)", astuple(case))
        return case

    def list(self) -> list[Case]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM cases ORDER BY updated_at DESC").fetchall()
        return [Case(**dict(row)) for row in rows]

    def get(self, case_id: str) -> Case | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
        return Case(**dict(row)) if row else None

    def update(self, case: Case) -> Case:
        with self._connect() as db:
            db.execute(
                """UPDATE cases SET title=?, practice_area=?, updated_at=?,
                       client_name=?, process_number=? WHERE id=?""",
                (
                    case.title,
                    case.practice_area,
                    case.updated_at,
                    case.client_name,
                    case.process_number,
                    case.id,
                ),
            )
        return case

    def get_or_create(self, case_id: str, advisor_id: str) -> Conversation:
        with self._connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO conversations VALUES (?, ?, ?)",
                (str(uuid4()), case_id, advisor_id),
            )
            row = db.execute(
                "SELECT * FROM conversations WHERE case_id=? AND advisor_id=?",
                (case_id, advisor_id),
            ).fetchone()
        return Conversation(**dict(row))

    def messages(self, conversation_id: str) -> list[ConversationMessage]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM messages WHERE conversation_id=? ORDER BY created_at, rowid",
                (conversation_id,),
            ).fetchall()
        return [
            ConversationMessage(
                row["id"],
                row["conversation_id"],
                row["role"],
                row["content"],
                row["created_at"],
                tuple(json.loads(row["tools_used"])),
            )
            for row in rows
        ]

    def add_message(self, message: ConversationMessage) -> None:
        with self._connect() as db:
            db.execute(
                "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)",
                (
                    message.id,
                    message.conversation_id,
                    message.role,
                    message.content,
                    message.created_at,
                    json.dumps(message.tools_used),
                ),
            )


class OpenAIProvider:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-5-mini")

    @property
    def configured(self) -> bool:
        return bool(self.api_key.strip())

    async def respond(self, instructions: str, messages: list[ConversationMessage]) -> str:
        if not self.configured:
            raise RuntimeError("CONFIGURATION_REQUIRED")
        from openai import OpenAI

        def call() -> str:
            client = OpenAI(api_key=self.api_key, timeout=30.0, max_retries=0)
            response = client.responses.create(
                model=self.model,
                instructions=instructions,
                input=[{"role": message.role, "content": message.content} for message in messages],
                max_output_tokens=1200,
                store=False,
            )
            return response.output_text

        return await asyncio.to_thread(call)
