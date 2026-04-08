"""Research Agent - Uses DuckDuckGo search (free, no key) + Groq for summarization."""

import json
from duckduckgo_search import DDGS


class ResearchAgent:
    def __init__(self, client):
        self.client = client
        self.model = "llama-3.3-70b-versatile"

    async def execute(self, query: str) -> dict:
        """Search the web using DuckDuckGo and summarize with Groq."""
        
        try:
            # Use DuckDuckGo for free web search (no API key needed!)
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5))
            
            if not results:
                return {
                    "action": "answered",
                    "query": query,
                    "summary": "No search results found. Please try a different query.",
                    "source": "no_results"
                }
            
            # Format search results
            search_summary = "\n".join([
                f"- {r['title']}: {r['body'][:200]}"
                for r in results
            ])
            
            # Use Groq to summarize the search results
            summary_prompt = f"""Based on these search results about "{query}", provide a concise summary of the key findings:

{search_summary}

Summary:"""

            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=500,
                messages=[{"role": "user", "content": summary_prompt}]
            )

            return {
                "action": "searched",
                "query": query,
                "summary": response.choices[0].message.content,
                "source": "duckduckgo_search",
                "result_count": len(results)
            }

        except Exception as e:
            # Fallback: answer from Groq's training knowledge
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=500,
                messages=[{"role": "user", "content": f"Answer this query based on your knowledge: {query}"}]
            )
            return {
                "action": "answered",
                "query": query,
                "summary": response.choices[0].message.content,
                "source": "knowledge_base",
                "note": f"Web search failed ({str(e)}), used Groq's knowledge base"
            }
