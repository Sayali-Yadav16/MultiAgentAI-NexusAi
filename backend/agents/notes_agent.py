"""Notes Agent - Specialized in note-taking and information retrieval (uses Groq)."""

import json


class NotesAgent:
    def __init__(self, client, db):
        self.client = client
        self.db = db
        self.model = "llama-3.3-70b-versatile"

    async def execute(self, user_message: str, instruction: str) -> dict:
        """Parse and execute notes-related operations."""
        
        extraction_prompt = f"""Extract note information from this message.
User message: "{user_message}"
Instruction: "{instruction}"

Return JSON only:
{{
  "action": "create|search|list|summarize",
  "title": "note title or null",
  "content": "note content or null",
  "tags": ["tag1"],
  "search_query": "search term or null"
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
            note_data = json.loads(text.strip())
        except:
            note_data = {"action": "list"}

        action = note_data.get("action", "list")

        if action == "create":
            note = self.db.create_note({
                "title": note_data.get("title", "Quick Note"),
                "content": note_data.get("content", user_message),
                "tags": note_data.get("tags", [])
            })
            return {"action": "created", "note": note}

        elif action == "search":
            notes = self.db.get_notes(search=note_data.get("search_query", ""))
            return {"action": "searched", "notes": notes, "count": len(notes)}

        elif action == "list":
            notes = self.db.get_notes()
            return {"action": "listed", "notes": notes, "count": len(notes)}

        elif action == "summarize":
            notes = self.db.get_notes()
            if not notes:
                return {"action": "summarized", "summary": "No notes found."}
            
            notes_text = "\n".join([f"- {n['title']}: {n['content'][:100]}" for n in notes[:10]])
            summary_response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=300,
                messages=[{"role": "user", "content": f"Summarize these notes briefly:\n{notes_text}"}]
            )
            return {"action": "summarized", "summary": summary_response.choices[0].message.content}

        return {"action": action, "status": "completed"}
