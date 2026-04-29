from langchain_tavily import TavilySearch

# Max 3 results per search — used by ResourceSourcingAgent to find free study materials
tavily_tool = TavilySearch(max_results=3)
