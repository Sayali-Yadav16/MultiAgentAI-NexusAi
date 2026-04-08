"""
Database Layer - SQLite for structured storage
In production, replace with PostgreSQL or MongoDB
"""

import sqlite3
import json
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
import os


class Database:
    def __init__(self, db_path: str = "nexus.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Create all tables if they don't exist."""
        conn = self._get_conn()
        cursor = conn.cursor()

        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                due_date TEXT,
                tags TEXT DEFAULT '[]',
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                location TEXT DEFAULT '',
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS notes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT DEFAULT '[]',
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_conversations_session ON conversations(session_id);
            CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
        """)

        conn.commit()
        conn.close()

        # Seed sample data if empty
        self._seed_if_empty()

    def _seed_if_empty(self):
        """Add sample data for demo purposes."""
        conn = self._get_conn()
        cursor = conn.cursor()
        count = cursor.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        conn.close()

        if count == 0:
            self.create_task({"title": "Review project proposal", "description": "Go through the Q2 proposal document", "priority": "high", "due_date": "2025-04-15", "tags": ["work", "review"], "status": "pending"})
            self.create_task({"title": "Setup development environment", "description": "Install dependencies and configure tools", "priority": "medium", "due_date": "2025-04-10", "tags": ["dev"], "status": "completed"})
            self.create_task({"title": "Write unit tests", "description": "Cover core agent functionality", "priority": "high", "tags": ["dev", "testing"], "status": "pending"})
            
            self.create_event({"title": "Team Standup", "description": "Daily sync", "start_time": "2025-04-08 09:00", "end_time": "2025-04-08 09:30", "location": "Zoom"})
            self.create_event({"title": "Hackathon Demo", "description": "Present NEXUS AI system", "start_time": "2025-04-12 14:00", "end_time": "2025-04-12 15:00", "location": "Main Hall"})
            
            self.create_note({"title": "Project Architecture", "content": "Multi-agent system with Primary Agent routing to TaskAgent, CalendarAgent, NotesAgent, and ResearchAgent. SQLite backend, FastAPI server, React frontend.", "tags": ["architecture", "dev"]})
            self.create_note({"title": "API Keys Needed", "content": "1. Anthropic API key for Claude models\n2. Optional: Tavily API for enhanced web search", "tags": ["setup"]})

    # ── Tasks ──────────────────────────────────────────────────────────────────

    def create_task(self, data: Dict) -> Dict:
        conn = self._get_conn()
        task = {
            "id": str(uuid.uuid4()),
            "title": data.get("title", "Untitled"),
            "description": data.get("description", ""),
            "status": data.get("status", "pending"),
            "priority": data.get("priority", "medium"),
            "due_date": data.get("due_date"),
            "tags": json.dumps(data.get("tags", [])),
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        conn.execute(
            "INSERT INTO tasks VALUES (:id,:title,:description,:status,:priority,:due_date,:tags,:created_at,:updated_at)",
            task
        )
        conn.commit()
        conn.close()
        task["tags"] = json.loads(task["tags"])
        return task

    def get_tasks(self, status: Optional[str] = None, priority: Optional[str] = None) -> List[Dict]:
        conn = self._get_conn()
        query = "SELECT * FROM tasks WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if priority:
            query += " AND priority = ?"
            params.append(priority)
        query += " ORDER BY created_at DESC"
        rows = conn.execute(query, params).fetchall()
        conn.close()
        tasks = []
        for row in rows:
            t = dict(row)
            t["tags"] = json.loads(t.get("tags", "[]"))
            tasks.append(t)
        return tasks

    def update_task(self, task_id: str, updates: Dict) -> Optional[Dict]:
        conn = self._get_conn()
        updates["updated_at"] = datetime.utcnow().isoformat()
        if "tags" in updates:
            updates["tags"] = json.dumps(updates["tags"])
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [task_id]
        conn.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?", values)
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", [task_id]).fetchone()
        conn.close()
        if row:
            t = dict(row)
            t["tags"] = json.loads(t.get("tags", "[]"))
            return t
        return None

    def delete_task(self, task_id: str) -> bool:
        conn = self._get_conn()
        result = conn.execute("DELETE FROM tasks WHERE id = ?", [task_id])
        conn.commit()
        conn.close()
        return result.rowcount > 0

    # ── Events ─────────────────────────────────────────────────────────────────

    def create_event(self, data: Dict) -> Dict:
        conn = self._get_conn()
        event = {
            "id": str(uuid.uuid4()),
            "title": data.get("title", "Untitled Event"),
            "description": data.get("description", ""),
            "start_time": data.get("start_time"),
            "end_time": data.get("end_time"),
            "location": data.get("location", ""),
            "created_at": datetime.utcnow().isoformat()
        }
        conn.execute(
            "INSERT INTO events VALUES (:id,:title,:description,:start_time,:end_time,:location,:created_at)",
            event
        )
        conn.commit()
        conn.close()
        return event

    def get_events(self, date: Optional[str] = None) -> List[Dict]:
        conn = self._get_conn()
        if date:
            rows = conn.execute("SELECT * FROM events WHERE start_time LIKE ? ORDER BY start_time", [f"{date}%"]).fetchall()
        else:
            rows = conn.execute("SELECT * FROM events ORDER BY start_time").fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def delete_event(self, event_id: str) -> bool:
        conn = self._get_conn()
        result = conn.execute("DELETE FROM events WHERE id = ?", [event_id])
        conn.commit()
        conn.close()
        return result.rowcount > 0

    # ── Notes ──────────────────────────────────────────────────────────────────

    def create_note(self, data: Dict) -> Dict:
        conn = self._get_conn()
        note = {
            "id": str(uuid.uuid4()),
            "title": data.get("title", "Untitled Note"),
            "content": data.get("content", ""),
            "tags": json.dumps(data.get("tags", [])),
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        conn.execute(
            "INSERT INTO notes VALUES (:id,:title,:content,:tags,:created_at,:updated_at)",
            note
        )
        conn.commit()
        conn.close()
        note["tags"] = json.loads(note["tags"])
        return note

    def get_notes(self, search: Optional[str] = None) -> List[Dict]:
        conn = self._get_conn()
        if search:
            rows = conn.execute(
                "SELECT * FROM notes WHERE title LIKE ? OR content LIKE ? ORDER BY updated_at DESC",
                [f"%{search}%", f"%{search}%"]
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM notes ORDER BY updated_at DESC").fetchall()
        conn.close()
        notes = []
        for row in rows:
            n = dict(row)
            n["tags"] = json.loads(n.get("tags", "[]"))
            notes.append(n)
        return notes

    def delete_note(self, note_id: str) -> bool:
        conn = self._get_conn()
        result = conn.execute("DELETE FROM notes WHERE id = ?", [note_id])
        conn.commit()
        conn.close()
        return result.rowcount > 0

    # ── Conversations ──────────────────────────────────────────────────────────

    def save_message(self, session_id: str, role: str, content: str):
        conn = self._get_conn()
        conn.execute(
            "INSERT INTO conversations VALUES (?,?,?,?,?)",
            [str(uuid.uuid4()), session_id, role, content, datetime.utcnow().isoformat()]
        )
        conn.commit()
        conn.close()

    def get_conversation_history(self, session_id: str, limit: int = 20) -> List[Dict]:
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM conversations WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?",
            [session_id, limit]
        ).fetchall()
        conn.close()
        return [dict(row) for row in reversed(rows)]
