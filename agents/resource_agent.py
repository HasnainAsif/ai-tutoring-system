from urllib.parse import urlparse

from graph.state import SourcedResource
from tools.tavily_search import get_tavily_tool

# Free educational sources we target
_SOURCE_MAP = {
    "khanacademy.org": ("Khan Academy", "video"),
    "ilmkidunya.com": ("ilmkidunya", "notes"),
    "youtube.com": ("YouTube", "video"),
    "youtu.be": ("YouTube", "video"),
}


def _classify_source(url: str) -> tuple[str, str]:
    """Return (source_name, resource_type) from URL domain."""
    domain = urlparse(url).netloc.lower().removeprefix("www.")
    for key, value in _SOURCE_MAP.items():
        if key in domain:
            return value
    return domain, "article"


def _search(query: str) -> list[dict]:
    result = get_tavily_tool().invoke({"query": query})
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        if "error" in result:
            raise RuntimeError(f"Tavily search failed: {result['error']}")
        return result.get("results", [])
    return []


def resource_agent_node(state: dict) -> dict:
    """Find 2-3 free resources for one topic via Tavily search."""
    topic = state["topic"]
    ptb_class = state["ptb_class"]
    subject = state["subject"]
    topic_name = topic["topic"]

    queries = [
        f"Khan Academy {topic_name} class {ptb_class} free",
        f"ilmkidunya {subject} class {ptb_class} {topic_name} notes",
    ]

    seen_urls: set[str] = set()
    resources: list[SourcedResource] = []

    for query in queries:
        for item in _search(query):
            url = item.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            source, resource_type = _classify_source(url)
            resources.append(
                SourcedResource(
                    topic=topic_name,
                    title=item.get("title", url),
                    url=url,
                    source=source,
                    resource_type=resource_type,
                )
            )
            if len(resources) >= 3:
                break
        if len(resources) >= 3:
            break

    return {"sourced_resources": resources}
