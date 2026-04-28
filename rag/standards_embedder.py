import glob
import json
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from config import EMBEDDING_MODEL

CHROMA_DIR = str(Path(__file__).parent.parent / "chroma_db")
COLLECTION_NAME = "ptb_curriculum"
DATA_DIR = str(Path(__file__).parent / "data" / "ptb_*.json")


def _load_documents() -> list[Document]:
    """Load all PTB JSON files and convert chapters to LangChain Documents."""
    docs = []
    for filepath in glob.glob(DATA_DIR):
        with open(filepath, encoding="utf-8") as f:
            chapters = json.load(f)
        for ch in chapters:
            page_content = (
                f"Chapter Title: {ch['chapter_title']}\n"
                f"Topics: {', '.join(ch['topics'])}\n"
                f"Learning Outcomes: {', '.join(ch['learning_outcomes'])}"
            )
            docs.append(Document(
                page_content=page_content,
                metadata={
                    "chapter_ref": ch["chapter_ref"],
                    "ptb_class": ch["ptb_class"],
                    "subject": ch["subject"],
                    "chapter_title": ch["chapter_title"],
                    "prerequisite_chapters": json.dumps(ch["prerequisite_chapters"]),
                },
            ))
    return docs


def _build_vectorstore() -> Chroma:
    """Load from disk if collection exists, otherwise embed and persist."""
    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)

    # If chroma_db directory exists and has data, load it directly
    chroma_path = Path(CHROMA_DIR)
    if chroma_path.exists() and any(chroma_path.iterdir()):
        return Chroma(
            persist_directory=CHROMA_DIR,
            embedding_function=embeddings,
            collection_name=COLLECTION_NAME,
        )

    # First run — embed all documents and persist to disk
    docs = _load_documents()
    return Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=CHROMA_DIR,
        collection_name=COLLECTION_NAME,
    )


# Module-level singleton — initialized once at import time
vectorstore = _build_vectorstore()