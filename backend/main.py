"""
NEXUS AI - Multi-Agent Task Management System
FastAPI Backend with Primary Agent + Sub-Agents Architecture
"""

import os
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uvicorn
import json
import asyncio
from datetime import datetime

from agents.primary_agent import PrimaryAgent
from database.db import Database
from tools.tool_registry import ToolRegistry

# Load environment variables from .env file
load_dotenv()

# ─── App Setup ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="NEXUS AI - Multi-Agent System",
    description="A multi-agent AI system for task, schedule, and information management",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Serve Frontend Static Files ──────────────────────────────────────────────
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="frontend")

# ─── Initialize Core Components ───────────────────────────────────────────────
db = Database()
tool_registry = ToolRegistry(db)
primary_agent = PrimaryAgent(tool_registry, db)


# ─── Request / Response Models ────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"
    user_id: Optional[str] = "user_1"

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    due_date: Optional[str] = None
    priority: Optional[str] = "medium"
    tags: Optional[List[str]] = []

class EventCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    start_time: str
    end_time: str
    location: Optional[str] = ""

class NoteCreate(BaseModel):
    title: str
    content: str
    tags: Optional[List[str]] = []


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    """Serve the frontend index.html"""
    # Try multiple possible paths for frontend
    possible_paths = [
        Path(__file__).parent / "frontend" / "index.html",  # Container: /app/frontend/index.html
        Path(__file__).parent.parent / "frontend" / "index.html",  # Local: /path/to/frontend/index.html
        Path("/app/frontend/index.html"),  # Direct Cloud Run path
    ]
    
    for frontend_path in possible_paths:
        if frontend_path.exists():
            return FileResponse(str(frontend_path), media_type="text/html")
    
    # Fallback to API response
    return {
        "name": "NEXUS AI Multi-Agent System",
        "version": "1.0.0",
        "status": "operational",
        "agents": ["primary", "task_agent", "calendar_agent", "notes_agent", "research_agent"]
    }

@app.get("/api/status")
async def status():
    return {
        "name": "NEXUS AI Multi-Agent System",
        "version": "1.0.0",
        "status": "operational",
        "agents": ["primary", "task_agent", "calendar_agent", "notes_agent", "research_agent"]
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


# ─── Chat Endpoint (Primary Agent) ────────────────────────────────────────────

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    Main chat endpoint - routes through the Primary Agent which
    orchestrates sub-agents based on intent.
    """
    try:
        result = await primary_agent.process(
            message=request.message,
            session_id=request.session_id,
            user_id=request.user_id
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """Streaming version of chat for real-time responses."""
    async def event_generator():
        async for chunk in primary_agent.stream_process(
            message=request.message,
            session_id=request.session_id,
            user_id=request.user_id
        ):
            yield f"data: {json.dumps(chunk)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ─── Tasks API ────────────────────────────────────────────────────────────────

@app.get("/api/tasks")
async def get_tasks(status: Optional[str] = None, priority: Optional[str] = None):
    tasks = db.get_tasks(status=status, priority=priority)
    return {"tasks": tasks, "count": len(tasks)}

@app.post("/api/tasks")
async def create_task(task: TaskCreate):
    created = db.create_task(task.dict())
    return {"task": created, "message": "Task created successfully"}

@app.put("/api/tasks/{task_id}")
async def update_task(task_id: str, updates: Dict[str, Any]):
    updated = db.update_task(task_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task": updated}

@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str):
    success = db.delete_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted"}


# ─── Calendar / Events API ────────────────────────────────────────────────────

@app.get("/api/events")
async def get_events(date: Optional[str] = None):
    events = db.get_events(date=date)
    return {"events": events, "count": len(events)}

@app.post("/api/events")
async def create_event(event: EventCreate):
    created = db.create_event(event.dict())
    return {"event": created, "message": "Event created successfully"}

@app.delete("/api/events/{event_id}")
async def delete_event(event_id: str):
    success = db.delete_event(event_id)
    if not success:
        raise HTTPException(status_code=404, detail="Event not found")
    return {"message": "Event deleted"}


# ─── Notes API ────────────────────────────────────────────────────────────────

@app.get("/api/notes")
async def get_notes(search: Optional[str] = None):
    notes = db.get_notes(search=search)
    return {"notes": notes, "count": len(notes)}

@app.post("/api/notes")
async def create_note(note: NoteCreate):
    created = db.create_note(note.dict())
    return {"note": created, "message": "Note created successfully"}

@app.delete("/api/notes/{note_id}")
async def delete_note(note_id: str):
    success = db.delete_note(note_id)
    if not success:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"message": "Note deleted"}


# ─── Agent Status API ─────────────────────────────────────────────────────────

@app.get("/api/agents/status")
async def agent_status():
    return {
        "primary_agent": {"status": "active", "model": "claude-sonnet-4-20250514"},
        "sub_agents": {
            "task_agent": {"status": "active", "specialty": "Task management & prioritization"},
            "calendar_agent": {"status": "active", "specialty": "Schedule & event management"},
            "notes_agent": {"status": "active", "specialty": "Note-taking & information retrieval"},
            "research_agent": {"status": "active", "specialty": "Web search & information gathering"},
        },
        "tools_registered": tool_registry.list_tools()
    }

@app.get("/api/agents/history")
async def agent_history(session_id: str = "default", limit: int = 20):
    history = db.get_conversation_history(session_id, limit)
    return {"history": history}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")
    uvicorn.run("main:app", host=host, port=port, reload=False)
