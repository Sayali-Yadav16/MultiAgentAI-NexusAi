"""
Primary Agent - Orchestrates all sub-agents using Groq (free tier) with LLaMA 3
Analyzes user intent and delegates to specialized sub-agents
"""

from groq import Groq
import json
import os
from datetime import datetime
from typing import AsyncGenerator, Dict, Any

from agents.task_agent import TaskAgent
from agents.calendar_agent import CalendarAgent
from agents.notes_agent import NotesAgent
from agents.research_agent import ResearchAgent


class PrimaryAgent:
    def __init__(self, tool_registry, db):
        # ✅ Free Groq API - get key from https://console.groq.com/
        # Set environment variable GROQ_API_KEY or it will prompt
        self.client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        self.model = "llama-3.3-70b-versatile"
        self.db = db
        self.tool_registry = tool_registry

        # Initialize sub-agents
        self.task_agent = TaskAgent(self.client, db)
        self.calendar_agent = CalendarAgent(self.client, db)
        self.notes_agent = NotesAgent(self.client, db)
        self.research_agent = ResearchAgent(self.client)

        self.system_prompt = """You are NEXUS, a powerful primary AI agent that coordinates a team of specialized sub-agents to help users manage their work and life efficiently.

You have access to these sub-agents:
1. **TaskAgent** - Creates, updates, prioritizes, and manages tasks
2. **CalendarAgent** - Manages events, schedules, and reminders  
3. **NotesAgent** - Stores and retrieves notes and information
4. **ResearchAgent** - Searches and summarizes information from the web

Your role:
- Understand the user's intent from their message
- Decide which sub-agent(s) to invoke
- Coordinate multi-step workflows across agents
- Synthesize results into a clear, helpful response

Always be proactive: if adding a task, also ask about scheduling time for it. If researching a topic, offer to save notes.

Current date/time: {datetime}

Respond in a friendly, professional manner. Be concise but thorough."""

    async def process(self, message: str, session_id: str = "default", user_id: str = "user_1") -> Dict[str, Any]:
        """Main processing pipeline through the primary agent."""
        
        # Get conversation history for context
        history = self.db.get_conversation_history(session_id, limit=10)
        messages = [{"role": h["role"], "content": h["content"]} for h in history]
        messages.append({"role": "user", "content": message})

        # Save user message
        self.db.save_message(session_id, "user", message)

        # Primary agent decides routing
        routing_response = await self._route_intent(message, messages)
        
        # Execute agent actions based on routing
        agent_results = await self._execute_agents(routing_response, message, user_id)
        
        # Synthesize final response
        final_response = await self._synthesize_response(message, agent_results, messages)
        
        # Save assistant response
        self.db.save_message(session_id, "assistant", final_response["content"])

        return {
            "response": final_response["content"],
            "agents_used": routing_response.get("agents", []),
            "actions_taken": agent_results,
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat()
        }

    async def _route_intent(self, message: str, history: list) -> Dict:
        """Use Groq to determine which agents to invoke."""
        routing_prompt = f"""Analyze this user message and determine which agents to invoke.
        
User message: "{message}"

Respond with JSON only:
{{
  "intent": "brief description of what user wants",
  "agents": ["list", "of", "agents", "to", "invoke"],
  "actions": {{
    "task_agent": "what to do or null",
    "calendar_agent": "what to do or null", 
    "notes_agent": "what to do or null",
    "research_agent": "search query or null"
  }},
  "is_multi_step": true/false
}}

Available agents: task_agent, calendar_agent, notes_agent, research_agent"""

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=500,
            messages=[{"role": "user", "content": routing_prompt}]
        )
        
        try:
            text = response.choices[0].message.content
            # Strip markdown code blocks if present
            text = text.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            return json.loads(text.strip())
        except:
            return {"agents": [], "actions": {}, "intent": message}

    async def _execute_agents(self, routing: Dict, message: str, user_id: str) -> list:
        """Execute the appropriate sub-agents."""
        results = []
        actions = routing.get("actions", {})

        if actions.get("task_agent"):
            result = await self.task_agent.execute(message, actions["task_agent"])
            results.append({"agent": "TaskAgent", "result": result})

        if actions.get("calendar_agent"):
            result = await self.calendar_agent.execute(message, actions["calendar_agent"])
            results.append({"agent": "CalendarAgent", "result": result})

        if actions.get("notes_agent"):
            result = await self.notes_agent.execute(message, actions["notes_agent"])
            results.append({"agent": "NotesAgent", "result": result})

        if actions.get("research_agent"):
            result = await self.research_agent.execute(actions["research_agent"])
            results.append({"agent": "ResearchAgent", "result": result})

        return results

    async def _synthesize_response(self, original_message: str, agent_results: list, history: list) -> Dict:
        """Synthesize all agent results into a coherent response."""
        
        results_summary = ""
        for r in agent_results:
            results_summary += f"\n[{r['agent']}]: {json.dumps(r['result'])}"

        synthesis_messages = [
            {"role": "system", "content": self.system_prompt.format(datetime=datetime.now().strftime("%Y-%m-%d %H:%M"))}
        ] + history[-4:] + [{
            "role": "user",
            "content": f"""Original user request: {original_message}

Agent results:{results_summary if results_summary else " No agents invoked - answer directly."}

Please provide a helpful, natural response to the user based on what was accomplished or what you know."""
        }]

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=1000,
            messages=synthesis_messages
        )

        return {"content": response.choices[0].message.content}

    async def stream_process(self, message: str, session_id: str, user_id: str) -> AsyncGenerator:
        """Streaming version of process."""
        # First get routing
        routing = await self._route_intent(message, [])
        agent_results = await self._execute_agents(routing, message, user_id)
        
        yield {"type": "agents_selected", "agents": routing.get("agents", [])}

        results_summary = ""
        for r in agent_results:
            results_summary += f"\n[{r['agent']}]: {json.dumps(r['result'])}"
            yield {"type": "agent_result", "agent": r["agent"], "result": r["result"]}

        history = self.db.get_conversation_history(session_id, limit=6)
        messages = [
            {"role": "system", "content": self.system_prompt.format(datetime=datetime.now().strftime("%Y-%m-%d %H:%M"))}
        ] + [{"role": h["role"], "content": h["content"]} for h in history]
        messages.append({
            "role": "user",
            "content": f"Original request: {message}\n\nAgent results:{results_summary}"
        })

        self.db.save_message(session_id, "user", message)

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=1000,
            messages=messages
        )
        
        full_text = response.choices[0].message.content
        yield {"type": "text_chunk", "content": full_text}

        self.db.save_message(session_id, "assistant", full_text)
        yield {"type": "done"}
