# 🧠 NEXUS AI — Multi-Agent Productivity System

> Hackathon submission: Multi-agent AI system for task, schedule, and information management using Anthropic Claude.

---

<img width="1919" height="813" alt="image" src="https://github.com/user-attachments/assets/0310905b-4ed4-4a22-89bb-6bc87f5420b2" />


Task Window 

<img width="1917" height="751" alt="image" src="https://github.com/user-attachments/assets/a28e95ad-3a55-477a-945e-dba131148394" />

New Task
<img width="1118" height="819" alt="image" src="https://github.com/user-attachments/assets/f5cb44dd-d888-462a-9776-a4931f8bc03a" />

Calendar
<img width="1919" height="684" alt="image" src="https://github.com/user-attachments/assets/c35a1b2b-600f-45af-bfa9-4073c16030b1" />

Add Event
<img width="735" height="753" alt="image" src="https://github.com/user-attachments/assets/77fa71ec-5415-4e13-9c34-abaf89bbfed2" />

Notes
<img width="1905" height="793" alt="image" src="https://github.com/user-attachments/assets/117f7b15-8951-4346-a2fa-d9ba260e2643" />

Add New Note
<img width="764" height="691" alt="image" src="https://github.com/user-attachments/assets/5a46af65-363a-4e25-9203-97b059694027" />

Agents
<img width="1919" height="807" alt="image" src="https://github.com/user-attachments/assets/8ab53b3d-168a-46f0-8c02-60d90c8607a5" />


## 🏗️ Architecture

```
User → Frontend (HTML/JS)
         ↓
   FastAPI Backend
         ↓
   Primary Agent (Claude claude-sonnet-4-20250514)
    ├── TaskAgent       → Creates/manages tasks in SQLite
    ├── CalendarAgent   → Manages events & schedule
    ├── NotesAgent      → Stores & retrieves notes
    └── ResearchAgent   → Web search via Anthropic tool
         ↓
   SQLite Database (nexus.db)
```

**Core Requirements Met:**
- ✅ Primary agent coordinating 4 sub-agents
- ✅ Structured data stored in SQLite database
- ✅ Multiple tools via MCP-style ToolRegistry (8 tools)
- ✅ Multi-step workflows (e.g., create task + schedule time)
- ✅ Deployed as API-based system (FastAPI REST + SSE streaming)

---

## 🔑 REQUIRED CHANGES (Do This First!)

### 1. Get Your Anthropic API Key
1. Go to **https://console.anthropic.com/**
2. Click **"Get API Keys"** → **"Create Key"**
3. Copy the key (starts with `sk-ant-...`)

### 2. Set the API Key

**Option A: Environment Variable (Recommended)**
```bash
# macOS / Linux
export ANTHROPIC_API_KEY="sk-ant-your-key-here"

# Windows (Command Prompt)
set ANTHROPIC_API_KEY=sk-ant-your-key-here

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

**Option B: .env file**
```bash
cd backend
cp .env.example .env
# Edit .env and replace: ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

### 3. Update Frontend API URL (if deploying remotely)
In `frontend/index.html`, line ~340:
```javascript
// Change this if your backend is not on localhost:8000
const API = 'http://localhost:8000';
```

---

## 🚀 How to Run

### Prerequisites
- Python 3.10+ 
- pip

### Step 1: Install Backend Dependencies
```bash
cd nexus-ai/backend
pip install -r requirements.txt
```

### Step 2: Set API Key (see above)
```bash
export ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

### Step 3: Start the Backend Server
```bash
cd nexus-ai/backend
python main.py
```
You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Step 4: Open the Frontend
Open `nexus-ai/frontend/index.html` directly in your browser.

That's it! 🎉

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | System info |
| GET | `/health` | Health check |
| POST | `/api/chat` | Chat with primary agent |
| POST | `/api/chat/stream` | Streaming chat (SSE) |
| GET | `/api/tasks` | List tasks |
| POST | `/api/tasks` | Create task |
| PUT | `/api/tasks/{id}` | Update task |
| DELETE | `/api/tasks/{id}` | Delete task |
| GET | `/api/events` | List events |
| POST | `/api/events` | Create event |
| DELETE | `/api/events/{id}` | Delete event |
| GET | `/api/notes` | List notes |
| POST | `/api/notes` | Create note |
| GET | `/api/agents/status` | Agent status + tools |
| GET | `/api/agents/history` | Conversation history |

**Interactive API Docs:** http://localhost:8000/docs

---

## 💬 Example Chat Prompts

Try these in the chat interface:

```
"Create a high priority task: Finish the presentation by Friday"
"Schedule a team meeting tomorrow at 2pm for 1 hour"
"What tasks are due this week?"
"Save a note: Our API uses FastAPI with SQLite backend"
"Research: What are the best practices for multi-agent AI systems?"
"Show me all my pending tasks sorted by priority"
"What's on my calendar today?"
"Summarize all my notes"
```

---

## 📁 Project Structure

```
nexus-ai/
├── backend/
│   ├── main.py                 # FastAPI app + all routes
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example           # Environment template
│   ├── agents/
│   │   ├── primary_agent.py   # Orchestrator agent
│   │   ├── task_agent.py      # Task management
│   │   ├── calendar_agent.py  # Schedule management
│   │   ├── notes_agent.py     # Note storage/retrieval
│   │   └── research_agent.py  # Web search agent
│   ├── database/
│   │   └── db.py              # SQLite ORM layer
│   └── tools/
│       └── tool_registry.py   # MCP-style tool registry
└── frontend/
    └── index.html             # Complete single-file UI
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| AI Model | Anthropic Claude claude-sonnet-4-20250514 |
| Backend | Python FastAPI |
| Database | SQLite (via stdlib) |
| Frontend | Vanilla HTML/CSS/JS |
| Agent Tools | Anthropic Web Search Tool |
| Server | Uvicorn (ASGI) |

---

## 🧪 Testing the API

```bash
# Health check
curl http://localhost:8000/health

# Chat with the agent
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a task: Review code", "session_id": "test"}'

# List tasks
curl http://localhost:8000/api/tasks

# Check agent status
curl http://localhost:8000/api/agents/status
```

---

## 🚢 Production Deployment

### Deploy Backend (Railway / Render / Fly.io)
1. Push code to GitHub
2. Connect to Railway/Render
3. Set environment variable: `ANTHROPIC_API_KEY`
4. Deploy — it auto-detects Python/FastAPI

### Deploy Frontend (Netlify / Vercel)
1. Update `const API = 'https://your-backend-url.com'` in `frontend/index.html`
2. Drag and drop the `frontend/` folder to Netlify

---

## 📝 Notes

- **Database:** SQLite `nexus.db` is auto-created in the `backend/` folder on first run with sample data
- **No API key = no AI responses**, but the REST endpoints (tasks, events, notes) still work
- **Web search:** Requires Anthropic API key with web search access (claude-sonnet-4 supports this)
- **Sessions:** Each browser tab gets its own session; history persists in the database
