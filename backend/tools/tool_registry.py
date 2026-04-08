"""
Tool Registry - Registers and manages all available tools (MCP-style)
Tools are exposed to agents for execution
"""

from typing import Dict, List, Callable, Any
from datetime import datetime
import json


class Tool:
    def __init__(self, name: str, description: str, func: Callable, parameters: Dict = None):
        self.name = name
        self.description = description
        self.func = func
        self.parameters = parameters or {}

    def execute(self, **kwargs) -> Any:
        return self.func(**kwargs)

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters
        }


class ToolRegistry:
    """MCP-compatible tool registry for all agent tools."""

    def __init__(self, db):
        self.db = db
        self._tools: Dict[str, Tool] = {}
        self._register_all_tools()

    def _register_all_tools(self):
        """Register all available tools."""

        # ── Task Tools ──────────────────────────────────────────────────────
        self.register(Tool(
            name="create_task",
            description="Create a new task with title, description, priority, and due date",
            func=lambda **kw: self.db.create_task(kw),
            parameters={"title": "str", "description": "str", "priority": "str", "due_date": "str", "tags": "list"}
        ))

        self.register(Tool(
            name="list_tasks",
            description="List all tasks, optionally filtered by status or priority",
            func=lambda **kw: self.db.get_tasks(**kw),
            parameters={"status": "str (optional)", "priority": "str (optional)"}
        ))

        self.register(Tool(
            name="complete_task",
            description="Mark a task as completed",
            func=lambda task_id, **kw: self.db.update_task(task_id, {"status": "completed"}),
            parameters={"task_id": "str"}
        ))

        # ── Calendar Tools ──────────────────────────────────────────────────
        self.register(Tool(
            name="create_event",
            description="Create a calendar event with title, start/end time, and location",
            func=lambda **kw: self.db.create_event(kw),
            parameters={"title": "str", "start_time": "str (YYYY-MM-DD HH:MM)", "end_time": "str", "location": "str"}
        ))

        self.register(Tool(
            name="list_events",
            description="List calendar events, optionally filtered by date",
            func=lambda **kw: self.db.get_events(**kw),
            parameters={"date": "str YYYY-MM-DD (optional)"}
        ))

        self.register(Tool(
            name="get_todays_schedule",
            description="Get all events scheduled for today",
            func=lambda **kw: self.db.get_events(date=datetime.now().strftime("%Y-%m-%d")),
            parameters={}
        ))

        # ── Notes Tools ─────────────────────────────────────────────────────
        self.register(Tool(
            name="create_note",
            description="Save a note with title and content",
            func=lambda **kw: self.db.create_note(kw),
            parameters={"title": "str", "content": "str", "tags": "list"}
        ))

        self.register(Tool(
            name="search_notes",
            description="Search through notes by keyword",
            func=lambda query="", **kw: self.db.get_notes(search=query),
            parameters={"query": "str"}
        ))

        # ── Utility Tools ───────────────────────────────────────────────────
        self.register(Tool(
            name="get_current_datetime",
            description="Get the current date and time",
            func=lambda **kw: {"datetime": datetime.now().isoformat(), "date": datetime.now().strftime("%Y-%m-%d"), "time": datetime.now().strftime("%H:%M")},
            parameters={}
        ))

        self.register(Tool(
            name="get_dashboard_summary",
            description="Get a summary of all tasks, events, and notes",
            func=self._dashboard_summary,
            parameters={}
        ))

    def _dashboard_summary(self, **kwargs) -> Dict:
        tasks = self.db.get_tasks()
        events = self.db.get_events()
        notes = self.db.get_notes()
        pending = [t for t in tasks if t.get("status") == "pending"]
        high_priority = [t for t in pending if t.get("priority") == "high"]
        today = datetime.now().strftime("%Y-%m-%d")
        today_events = [e for e in events if e.get("start_time", "").startswith(today)]
        return {
            "total_tasks": len(tasks),
            "pending_tasks": len(pending),
            "high_priority_tasks": len(high_priority),
            "total_events": len(events),
            "todays_events": len(today_events),
            "total_notes": len(notes)
        }

    def register(self, tool: Tool):
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        return self._tools.get(name)

    def list_tools(self) -> List[Dict]:
        return [t.to_dict() for t in self._tools.values()]

    def execute(self, tool_name: str, **kwargs) -> Any:
        tool = self.get(tool_name)
        if not tool:
            raise ValueError(f"Tool '{tool_name}' not found")
        return tool.execute(**kwargs)
