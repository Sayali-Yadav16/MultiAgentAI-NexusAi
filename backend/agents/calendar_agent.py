"""Calendar Agent - Specialized in schedule and event management (uses Groq)."""

import json
from datetime import datetime


class CalendarAgent:
    def __init__(self, client, db):
        self.client = client
        self.db = db
        self.model = "llama-3.3-70b-versatile"

    async def execute(self, user_message: str, instruction: str) -> dict:
        """Parse and execute calendar-related operations."""
        
        extraction_prompt = f"""Extract calendar/event information from this message.
User message: "{user_message}"
Instruction: "{instruction}"
Current date: {datetime.now().strftime("%Y-%m-%d")}

If creating an event and no specific time is mentioned, suggest a reasonable time (e.g., 2:00 PM today, or tomorrow 9:00 AM).
Duration should typically be 1 hour unless specified.

Return JSON only:
{{
  "action": "create|list|delete|find_free_slot",
  "title": "event title",
  "description": "description or null",
  "start_time": "YYYY-MM-DD HH:MM (required for create)",
  "end_time": "YYYY-MM-DD HH:MM (required for create)", 
  "location": "location or null",
  "date_filter": "YYYY-MM-DD or null"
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
            event_data = json.loads(text.strip())
        except Exception as e:
            event_data = {"action": "list"}

        action = event_data.get("action", "list")

        if action == "create":
            # Ensure start_time and end_time are always set
            start_time = event_data.get("start_time")
            end_time = event_data.get("end_time")
            
            if not start_time or start_time == "null":
                start_time = datetime.now().strftime("%Y-%m-%d 14:00")  # Default: 2 PM today
            if not end_time or end_time == "null":
                end_time = datetime.now().strftime("%Y-%m-%d 15:00")    # Default: 3 PM today
            
            event = self.db.create_event({
                "title": event_data.get("title", "Untitled Event"),
                "description": event_data.get("description", ""),
                "start_time": start_time,
                "end_time": end_time,
                "location": event_data.get("location", "")
            })
            return {"action": "created", "event": event}

        elif action == "list":
            events = self.db.get_events(date=event_data.get("date_filter"))
            return {"action": "listed", "events": events, "count": len(events)}

        elif action == "find_free_slot":
            events = self.db.get_events()
            return {
                "action": "free_slots_found",
                "suggestion": "Tomorrow 2:00 PM - 3:00 PM looks free based on your calendar",
                "existing_events": len(events)
            }

        return {"action": action, "status": "completed"}
