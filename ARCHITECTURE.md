# NEXUS AI System Architecture (Free APIs)

## High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                      NEXUS AI Backend (FastAPI)                  │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  PRIMARY AGENT (Groq LLaMA 3.3 70B)                             │
│  ├─ Intent Routing                                              │
│  ├─ Multi-Agent Orchestration                                  │
│  └─ Response Synthesis                                          │
│           ↓                    ↓                    ↓             │
│    ┌──────────────┐    ┌──────────────┐   ┌──────────────┐    │
│    │  Task Agent  │    │Calendar Agent│   │ Notes Agent  │    │
│    │  (Groq LLM)  │    │ (Groq LLM)   │   │ (Groq LLM)   │    │
│    └──────────────┘    └──────────────┘   └──────────────┘    │
│           ↓                    ↓                    ↓             │
│    ┌─────────────────────────────────────────────────────┐     │
│    │         SQLite Database (Local)                    │     │
│    │  • Tasks  • Events  • Notes  • History            │     │
│    └─────────────────────────────────────────────────────┘     │
│            ↑ (Optional)                                         │
│    ┌──────────────────────────────┐                            │
│    │  Research Agent (Hybrid)     │                            │
│    │  • DuckDuckGo Search         │                            │
│    │  • Groq Summarization        │                            │
│    └──────────────────────────────┘                            │
│             ↓          ↓                                         │
│        DuckDuckGo   Groq LLM                                   │
│        Search API    Chat API                                   │
│        (Free)        (Free Tier)                               │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Primary Agent (Routing & Orchestration)
```
┌─────────────────────────────────────────────┐
│         PRIMARY AGENT (Groq)                │
├─────────────────────────────────────────────┤
│                                             │
│ receive_message()                           │
│   ↓                                         │
│ save_to_history()                          │
│   ↓                                         │
│ groq.route_intent()  ← Determines agents   │
│   │                                         │
│   ├─→ Task Agent        [if task mention]  │
│   ├─→ Calendar Agent    [if date mention]  │
│   ├─→ Notes Agent       [if save mention]  │
│   ├─→ Research Agent    [if search query]  │
│   │                                         │
│   ↓                                         │
│ aggregate_results()                        │
│   ↓                                         │
│ groq.synthesize_response()  ← Final answer │
│   ↓                                         │
│ save_to_history()                          │
│   ↓                                         │
│ return_to_frontend()                       │
│                                             │
└─────────────────────────────────────────────┘

Model: llama-3.3-70b-versatile (Groq Free Tier)
```

### 2. Sub-Agents (Specialized Tasks)

#### Task Agent
```
Input: "Create a task: finish project by Friday"
  ↓
Groq: Extract(title, description, due_date, priority)
  ↓
Output JSON: {
  "action": "create",
  "title": "finish project",
  "due_date": "2026-04-11",
  "priority": "high"
}
  ↓
Database: INSERT INTO tasks
  ↓
Return: Success confirmation
```

#### Calendar Agent
```
Input: "Schedule a meeting next Tuesday at 2 PM"
  ↓
Groq: Extract(title, start_time, end_time)
  ↓
Output JSON: {
  "action": "create",
  "title": "meeting",
  "start_time": "2026-04-08 14:00"
}
  ↓
Database: INSERT INTO events
  ↓
Return: Success confirmation
```

#### Notes Agent
```
Input: "Save note: Remember to call mom"
  ↓
Groq: Extract(title, content, tags)
  ↓
Output JSON: {
  "action": "create",
  "title": "Call mom",
  "content": "Remember to call mom"
}
  ↓
Database: INSERT INTO notes
  ↓
Return: Success confirmation
```

#### Research Agent (Hybrid)
```
Input: "Search for latest AI news"
  ↓
DuckDuckGo: Search(query="latest AI news")
  ↓
Results: [{title, body, url}, ...]
  ↓
Groq: Summarize(results)
  ↓
Groq Response: "Recent AI developments show..."
  ↓
Return: Summary + Sources
```

### 3. Database

```
SQLite Database Schema
───────────────────────────────────────

TASKS
├─ id (PRIMARY KEY)
├─ title
├─ description
├─ due_date
├─ priority [high|medium|low]
├─ status [pending|completed]
├─ created_at
└─ tags (JSON)

EVENTS
├─ id (PRIMARY KEY)
├─ title
├─ description
├─ start_time
├─ end_time
├─ location
├─ created_at
└─ tags (JSON)

NOTES
├─ id (PRIMARY KEY)
├─ title
├─ content
├─ created_at
├─ updated_at
└─ tags (JSON)

CONVERSATIONS
├─ session_id
├─ role [user|assistant]
├─ content
├─ created_at
└─ timestamp
```

## Data Flow Examples

### Example 1: Task Creation with Calendar Integration

```
User: "Create task: Project deadline Friday, block 2 hours"

┌────────────────────────────────────────────────────┐
│         PRIMARY AGENT receives message             │
└─────────────────┬──────────────────────────────────┘
                  │
                  ├─→ Groq: Analyze intent
                  │   "intent": "create_task_and_schedule"
                  │   "agents": ["task_agent", "calendar_agent"]
                  │
                  ├─→ TASK AGENT
                  │   Groq: Extract task data
                  │   Database: INSERT INTO tasks
                  │   Return: ✓ Task created
                  │
                  ├─→ CALENDAR AGENT  
                  │   Groq: Extract event data
                  │   Database: INSERT INTO events
                  │   Return: ✓ Event created
                  │
                  └─→ SYNTHESIS
                      Groq: Combine results
                      Return: "Task created & calendar blocked!"
```

### Example 2: Research with Summary

```
User: "Research Python asyncio best practices"

┌────────────────────────────────────────────────────┐
│       PRIMARY AGENT routes to RESEARCH AGENT       │
└─────────────────┬──────────────────────────────────┘
                  │
                  ├─→ DuckDuckGo Search
                  │   Query: "Python asyncio best practices"
                  │   Results: [
                  │     {title: "Asyncio Docs", body: "..."},
                  │     {title: "Real Python", body: "..."},
                  │     {...}
                  │   ]
                  │
                  ├─→ Groq Summarize
                  │   Input: Raw search results
                  │   Groq: "Asyncio best practices include..."
                  │
                  └─→ Return
                      "Recent sources recommend:
                       • Use async/await syntax
                       • Handle exceptions properly
                       • ..."
```

## Technology Stack

```
FRONTEND              BACKEND              DATABASE    EXTERNAL APIs
═════════════════════════════════════════════════════════════════════

React/Vue     ←→    FastAPI            ←→  SQLite    ←→  Groq LLM
(Vite)               (Python)                         (Free Tier)
                     
                     Sub-Agents:                       DuckDuckGo
                     • Task Agent                      (Search)
                     • Calendar Agent
                     • Notes Agent
                     • Research Agent
```

## API Endpoints

```
POST /chat                    - Send message to Primary Agent
  Request:  { message, session_id, user_id }
  Response: { response, agents_used, actions_taken }

GET /tasks                    - List all tasks
GET /tasks/{id}              - Get specific task
POST /tasks                  - Create task
PUT /tasks/{id}              - Update task
DELETE /tasks/{id}           - Delete task

GET /events                  - List all events  
GET /events/{id}            - Get specific event
POST /events                - Create event
PUT /events/{id}            - Update event
DELETE /events/{id}         - Delete event

GET /notes                   - List all notes
GET /notes/{id}             - Get specific note
POST /notes                 - Create note
PUT /notes/{id}             - Update note
DELETE /notes/{id}          - Delete note

GET /docs                    - Swagger UI Documentation
GET /redoc                   - ReDoc Documentation
```

## Deployment Architecture

```
┌─────────────────────────────────────┐
│      NEXUS AI System (Your PC)      │
├─────────────────────────────────────┤
│                                     │
│  Backend Service (FastAPI)          │
│  ├─ Port: 8000                      │
│  └─ Process: Python 3.9+            │
│                                     │
│  Database (SQLite)                  │
│  └─ File: ./nexus.db                │
│                                     │
│  Environment                        │
│  └─ .env: GROQ_API_KEY              │
│                                     │
└─────────────────────────────────────┘
         ↑                    ↓
    Frontend            External APIs
    (Browser)           • Groq LLM
    localhost:3000      • DuckDuckGo
```

## Security Model

```
REST API
├─ Public endpoints (no auth for now)
├─ Session-based conversation history
└─ Local database (no external data storage)

API Keys
├─ Groq API Key: Stored in .env (NOT in code)
├─ DuckDuckGo: No API key needed
└─ Practice: Never commit .env to git

Database Security
├─ Local SQLite (no network exposure)
├─ User data isolation via session_id
└─ CORS enabled for frontend origin
```

## Performance Characteristics

```
Component              Latency      Throughput    Limits
─────────────────────────────────────────────────────────

Groq LLM              500ms - 2s    ~30 req/min   9K requests/day
DuckDuckGo Search     1s - 3s       Unlimited     None (free)
SQLite Database       10-100ms      High          Sync I/O
Network RTT           50-200ms      -             -

Total Latency (A2A)
  User Message → Groq Decision → Sub-Agent → Result Synthesis → Response
  ≈ 1.5s - 4s (depends on agent complexity)
```

## Scaling Considerations

For production with higher loads:
1. **Upgrade Groq Tier** - Pay for higher rate limits
2. **Add Caching Layer** - Redis for responses
3. **Switch Database** - PostgreSQL for concurrent access
4. **Implement Queue** - Celery for async tasks
5. **Load Balancer** - Distribute across multiple workers

---

**Current Setup: Perfect for personal/small team use (100% free!)**
