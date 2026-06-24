import os
from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()

def web_search(query: str) -> str:
    """Search the web using Tavily and return summarized results."""
    try:
        client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

        response = client.search(
            query=query,
            search_depth="basic",
            max_results=5
        )

        results = response.get("results", [])

        if not results:
            return "No results found for your query."

        formatted = f"Web Search Results for: {query}\n\n"
        for i, r in enumerate(results, 1):
            formatted += f"{i}. {r['title']}\n"
            formatted += f"{r['content']}\n"
            formatted += f"Source: {r['url']}\n\n"

        return formatted

    except Exception as e:
        return f"Search failed: {str(e)}"