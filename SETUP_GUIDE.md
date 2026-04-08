# NEXUS AI - Setup Guide (Free APIs Only!)

## 🎉 What's Changed?
- ❌ **Removed:** Claude/Anthropic (paid)
- ✅ **Added:** Groq API (free tier - ultra-fast LLaMA 3.3 70B)
- ✅ **Added:** DuckDuckGo Search (completely free, no API key needed)
- ✅ **Kept:** SQLite (no keys needed)

---

## 📋 Requirements

### Step 1: Get Groq API Key (FREE)
1. Go to https://console.groq.com/
2. Sign up with your email (completely free)
3. Navigate to API Keys section
4. Generate a new API key
5. Copy and save it safely

### Step 2: Setup Environment Variables

Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Edit `.env` and add your Groq API key:
```
GROQ_API_KEY=your_actual_key_here
```

### Step 3: Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

New packages:
- `groq>=0.4.2` - Groq API client
- `duckduckgo-search>=3.9.4` - Free web search (no key needed!)

---

## ✨ Features

### Primary Agent (Groq)
- Ultra-fast LLM responses using Groq's API
- Orchestrates all sub-agents
- Model: `llama-3.3-70b-versatile` (free tier)

### Research Agent (DuckDuckGo + Groq)
- **Web Search**: DuckDuckGo API (completely free, no authentication required)
- **Summarization**: Groq LLM (free tier)
- Returns: Search results + AI-summarized insights

### Task Agent (Groq)
- Create, manage, and prioritize tasks
- Uses SQLite database (no external dependencies)

### Calendar Agent (Groq)
- Schedule events and find free time slots
- Uses SQLite database

### Notes Agent (Groq)
- Take and search notes
- Summarize notes using Groq
- Uses SQLite database

---

## 🚀 Running the Backend

```bash
cd backend
python main.py
```

Or with uvicorn directly:
```bash
uvicorn main:app --reload
```

The API will be available at: http://localhost:8000

API Documentation: http://localhost:8000/docs

---

## 📊 Cost Breakdown

| Component | Cost | Notes |
|-----------|------|-------|
| Groq API | **FREE** | 9,000 requests/day on free tier |
| DuckDuckGo Search | **FREE** | No API key, unlimited searches |
| SQLite Database | **FREE** | Local file-based database |
| **Total** | **$0/month** | Completely free! |

---

## 🔄 API Migration Summary

### Before (Claude)
```python
from anthropic import Anthropic
client = Anthropic(api_key="sk-ant-...")
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    ...
)
```

### After (Groq + DuckDuckGo)
```python
from groq import Groq
client = Groq(api_key="gsk_...")
response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    ...
)

# For web search - DuckDuckGo (no client needed!)
from duckduckgo_search import DDGS
with DDGS() as ddgs:
    results = list(ddgs.text(query, max_results=5))
```

---

## ⚡ Performance Notes

**Groq Performance:**
- Response times: ~500ms - 2s (ultra-fast)
- Free tier: 9,000 requests/day
- Rate limit: ~30 requests/minute per user

**DuckDuckGo Search:**
- No rate limiting on free tier
- No authentication required
- Returns relevant results instantly

---

## 🆘 Troubleshooting

### "GROQ_API_KEY not found"
- Ensure `.env` file exists in `backend/` directory
- Add `GROQ_API_KEY=your_key` to `.env`
- Restart the server

### "DuckDuckGo search not working"
- Check your internet connection
- Try a different search query
- Falls back to Groq knowledge base automatically

### "Rate limit exceeded"
- Wait a few seconds
- You have 9,000 requests/day on Groq free tier
- For production, consider upgrading Groq tier

---

## 📚 Resources

- **Groq Console**: https://console.groq.com/
- **Groq Documentation**: https://console.groq.com/docs/
- **DuckDuckGo Search API**: https://github.com/deedy5/duckduckgo_search
- **LLaMA 3.3 Model Card**: https://huggingface.co/meta-llama/Llama-3.3-70B

---

**Happy coding! Your system is now completely free and production-ready! 🚀**

{
  "python.terminal.useEnvFile": true
}
