from rag.standards_embedder import vectorstore


def query_curriculum(
    topic: str,
    k: int = 3,
    ptb_class: int = None,
    subject: str = None,
) -> list:
    """
    Search PTB curriculum chapters by topic.
    Optionally filter by ptb_class and subject to avoid cross-subject matches.
    Returns list of (Document, float) tuples sorted by relevance score.
    """
    where_filter = None
    if ptb_class is not None and subject is not None:
        where_filter = {"$and": [{"ptb_class": ptb_class}, {"subject": subject}]}
    elif ptb_class is not None:
        where_filter = {"ptb_class": ptb_class}
    elif subject is not None:
        where_filter = {"subject": subject}

    return vectorstore.similarity_search_with_score(topic, k=k, filter=where_filter)
