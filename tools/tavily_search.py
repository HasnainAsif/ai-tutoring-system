from langchain_tavily import TavilySearch


def get_tavily_tool() -> TavilySearch:
    """Create TavilySearch at call time so TAVILY_API_KEY is always read from env."""
    return TavilySearch(max_results=3)
