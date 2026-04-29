import json
from typing import List

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from config import CURRICULUM_MODEL
from graph.state import AlignedStandard, TutoringState
from rag.standards_retriever import query_curriculum

# L2 distance threshold — above this means no confident chapter match
MATCH_THRESHOLD = 1.0


class VerifiedStandard(BaseModel):
    chapter_ref: str
    chapter_title: str
    learning_outcomes: List[str]
    subject: str
    ptb_class: int
    reasoning: str


def curriculum_node(state: TutoringState) -> dict:
    """Match each diagnosed gap to its PTB curriculum chapter using RAG + LLM confirmation."""
    ptb_class = state["ptb_class"]
    subject = state["subject"]
    llm = ChatOpenAI(model=CURRICULUM_MODEL).with_structured_output(VerifiedStandard)

    aligned_standards: List[AlignedStandard] = []

    for gap in state["diagnosed_gaps"]:
        topic = gap["topic"]
        docs_with_scores = query_curriculum(topic, k=3, ptb_class=ptb_class, subject=subject)

        if not docs_with_scores:
            return {
                "error_message": (
                    f"No curriculum chapters found for '{topic}'. "
                    "Please check the topic name and try again."
                )
            }

        best_doc, best_score = docs_with_scores[0]

        # L2 distance: lower = more similar; > 1.0 means no confident match
        if best_score > MATCH_THRESHOLD:
            return {
                "error_message": (
                    f"Could not confidently match '{topic}' to any PTB chapter "
                    f"(best L2 distance: {best_score:.2f}). Please check the topic name and try again."
                )
            }

        candidates = "\n".join(
            f"- [distance={score:.4f}] {doc.metadata['chapter_ref']}: {doc.page_content}"
            for doc, score in docs_with_scores
        )

        prompt = f"""You are a curriculum alignment agent for Punjab Text Board (PTB).

Gap topic: "{topic}"
Student class: {ptb_class}, Subject: {subject}

Candidate chapters (lower distance = better match):
{candidates}

Select the best matching chapter. Extract chapter_ref, chapter_title, learning_outcomes (as a list), subject, and ptb_class from it.
"""
        verified: VerifiedStandard = llm.invoke(prompt)

        # prerequisite_chapters is stored as JSON string in ChromaDB metadata
        prereqs = json.loads(best_doc.metadata.get("prerequisite_chapters", "[]"))

        aligned_standards.append(
            AlignedStandard(
                topic=topic,
                chapter_ref=verified.chapter_ref,
                chapter_title=verified.chapter_title,
                learning_outcomes=verified.learning_outcomes,
                prerequisite_chapters=prereqs,
                subject=verified.subject,
                ptb_class=verified.ptb_class,
            )
        )

    reasoning_entry = (
        f"CurriculumAgent: aligned {len(aligned_standards)} topics to PTB chapters "
        f"for class {ptb_class} {subject}."
    )

    return {
        "aligned_standards": aligned_standards,
        "reasoning_trace": state["reasoning_trace"] + [reasoning_entry],
    }
