"""
SQLite-based conversation memory for Sir-Kit.
"""
from __future__ import annotations

import asyncio
import json
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from loguru import logger

from sirkit.config import get_config


@dataclass
class Conversation:
    """Represents a conversation session."""
    id: str
    created_at: float
    updated_at: float
    title: str = ""
    system_prompt: str = ""


@dataclass
class Message:
    """Represents a single message in a conversation."""
    id: int
    conversation_id: str
    role: str  # system, user, assistant
    content: str
    timestamp: float
    tokens: int = 0


class ConversationMemory:
    """
    SQLite-based conversation memory.
    Provides persistent storage for conversations and messages.
    """

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            cfg = get_config()
            db_path = str(Path(cfg.data_dir) / "memory" / "conversations.db")
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the database schema."""
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    title TEXT DEFAULT '',
                    system_prompt TEXT DEFAULT ''
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    tokens INTEGER DEFAULT 0,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_timestamp
                ON messages(timestamp)
            """)
            conn.commit()
        logger.info(f"Conversation memory initialized at {self.db_path}")

    @contextmanager
    def _get_conn(self):
        """Get a database connection with proper cleanup."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def create_conversation(self, conversation_id: str, system_prompt: str = "") -> Conversation:
        """Create a new conversation."""
        now = time.time()
        title = "New Conversation"
        with self._get_conn() as conn:
            conn.execute(
                "INSERT INTO conversations (id, created_at, updated_at, title, system_prompt) VALUES (?, ?, ?, ?, ?)",
                (conversation_id, now, now, title, system_prompt)
            )
            conn.commit()
        return Conversation(
            id=conversation_id,
            created_at=now,
            updated_at=now,
            title=title,
            system_prompt=system_prompt
        )

    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT id, created_at, updated_at, title, system_prompt FROM conversations WHERE id = ?",
                (conversation_id,)
            ).fetchone()
            if row:
                return Conversation(
                    id=row["id"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                    title=row["title"],
                    system_prompt=row["system_prompt"]
                )
        return None

    def list_conversations(self, limit: int = 50, offset: int = 0) -> list[Conversation]:
        """List conversations, most recent first."""
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT id, created_at, updated_at, title, system_prompt FROM conversations ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
            return [
                Conversation(
                    id=row["id"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                    title=row["title"],
                    system_prompt=row["system_prompt"]
                )
                for row in rows
            ]

    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and all its messages."""
        with self._get_conn() as conn:
            cursor = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            conn.commit()
            return cursor.rowcount > 0

    def update_conversation_title(self, conversation_id: str, title: str) -> bool:
        """Update conversation title."""
        now = time.time()
        with self._get_conn() as conn:
            cursor = conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, now, conversation_id)
            )
            conn.commit()
            return cursor.rowcount > 0

    def add_message(self, conversation_id: str, role: str, content: str, tokens: int = 0) -> Message:
        """Add a message to a conversation."""
        now = time.time()
        with self._get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO messages (conversation_id, role, content, timestamp, tokens) VALUES (?, ?, ?, ?, ?)",
                (conversation_id, role, content, now, tokens)
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id)
            )
            conn.commit()
            message_id = cursor.lastrowid
        return Message(
            id=message_id,
            conversation_id=conversation_id,
            role=role,
            content=content,
            timestamp=now,
            tokens=tokens
        )

    def get_messages(self, conversation_id: str, limit: int = 100, offset: int = 0) -> list[Message]:
        """Get messages for a conversation, most recent first."""
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT id, conversation_id, role, content, timestamp, tokens FROM messages WHERE conversation_id = ? ORDER BY timestamp DESC LIMIT ? OFFSET ?",
                (conversation_id, limit, offset)
            ).fetchall()
            return [
                Message(
                    id=row["id"],
                    conversation_id=row["conversation_id"],
                    role=row["role"],
                    content=row["content"],
                    timestamp=row["timestamp"],
                    tokens=row["tokens"]
                )
                for row in reversed(rows)  # Return in chronological order
            ]

    def get_recent_messages(self, conversation_id: str, max_tokens: int = 4000) -> list[Message]:
        """Get recent messages up to a token limit."""
        messages = self.get_messages(conversation_id, limit=100)
        # Simple token estimation: ~4 chars per token
        total_chars = 0
        result = []
        for msg in reversed(messages):  # Start from most recent
            msg_chars = len(msg.content)
            if total_chars + msg_chars > max_tokens * 4:
                break
            total_chars += msg_chars
            result.insert(0, msg)  # Prepend to maintain chronological order
        return result

    def get_message_count(self, conversation_id: str) -> int:
        """Get total message count for a conversation."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT COUNT(*) as count FROM messages WHERE conversation_id = ?",
                (conversation_id,)
            ).fetchone()
            return row["count"] if row else 0


# Global memory instance
_memory: Optional[ConversationMemory] = None


def get_memory() -> ConversationMemory:
    """Get the global memory instance."""
    global _memory
    if _memory is None:
        _memory = ConversationMemory()
    return _memory