"""Task Agent - Specialized in task management operations (uses Groq)."""

import json
from datetime import datetime
import uuid


class TaskAgent:
    def __init__(self, client, db):
        self.client = client
        self.db = db
        self.model = "llama-3.3-70b-versatile"

    async def execute(self, user_message: str, instruction: str) -> dict:
        """Parse and execute task-related operations."""
        
        # Use Groq to extract structured task data
        extraction_prompt = f"""Extract task information from this message.
User message: "{user_message}"
Instruction: "{instruction}"

Return JSON only:
{{
  "action": "create|update|delete|list|prioritize",
  "title": "task title if creating",
  "description": "task description",
  "due_date": "YYYY-MM-DD or null",
  "priority": "high|medium|low",
  "tags": ["tag1", "tag2"],
  "task_id": "id if updating/deleting or null"
}}"""

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=300,
            messages=[{"role": "user", "content": extraction_prompt}]
        )

        try:
            text = response.choices[0].message.content.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            task_data = json.loads(text.strip())
        except:
            task_data = {"action": "list"}

        action = task_data.get("action", "list")

        if action == "create":
            task = self.db.create_task({
                "title": task_data.get("title", "Untitled Task"),
                "description": task_data.get("description", ""),
                "due_date": task_data.get("due_date"),
                "priority": task_data.get("priority", "medium"),
                "tags": task_data.get("tags", []),
                "status": "pending"
            })
            return {"action": "created", "task": task}

        elif action == "list":
            tasks = self.db.get_tasks()
            return {"action": "listed", "tasks": tasks, "count": len(tasks)}

        elif action == "prioritize":
            tasks = self.db.get_tasks(status="pending")
            # Sort by priority
            priority_order = {"high": 0, "medium": 1, "low": 2}
            sorted_tasks = sorted(tasks, key=lambda t: priority_order.get(t.get("priority", "medium"), 1))
            return {"action": "prioritized", "tasks": sorted_tasks[:5]}

        return {"action": action, "status": "completed"}
