# FLAG: This tool wraps the same ChromaDB vectorstore used by query_curriculum()
# in rag/standards_retriever.py. Use this tool when binding to an LLM via
# bind_tools(). Use query_curriculum() directly when calling from agent code
# without tool-binding (e.g. Step 7 curriculum_agent). Decide per agent.

from langchain_core.tools.retriever import create_retriever_tool

from rag.standards_embedder import vectorstore


def get_standards_tool(ptb_class: int, subject: str):
    """Return a retriever tool scoped to the given class and subject."""
    retriever = vectorstore.as_retriever(
        search_kwargs={
            "k": 3,
            "filter": {"$and": [{"ptb_class": ptb_class}, {"subject": subject}]},
        }
    )
    return create_retriever_tool(
        retriever,
        "standards_lookup", # tool name
        f"Search PTB curriculum chapters for class {ptb_class} {subject} by topic.",  # tool description
    )
