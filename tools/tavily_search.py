import os

from langchain_tavily import TavilySearch

# Mock results returned when USE_TAVILY=False — covers common free educational sources
_MOCK_RESULTS = [
    {
        "title": "Khan Academy — Free Math Lessons",
        "url": "https://www.khanacademy.org/math",
    },
    {
        "title": "ilmkidunya — Class Notes & Past Papers",
        "url": "https://www.ilmkidunya.com/notes",
    },
    {
        "title": "YouTube — Math with Mr. J",
        "url": "https://www.youtube.com/c/MathWithMrJ",
    },
]


def get_tavily_tool() -> TavilySearch:
    """Create TavilySearch at call time so TAVILY_API_KEY is always read from env."""
    return TavilySearch(max_results=3)


def search(query: str) -> list[dict]:
    """Run a search query. Uses Tavily when USE_TAVILY=True, mock data otherwise."""
    use_tavily = os.getenv("USE_TAVILY", "False").strip().lower() == "true"
    if not use_tavily:
        return _MOCK_RESULTS
    result = get_tavily_tool().invoke({"query": query})
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        if "error" in result:
            raise RuntimeError(f"Tavily search failed: {result['error']}")
        return result.get("results", [])
    return []
