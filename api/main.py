import uuid
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI

from api.schemas import AnalyzeRequest, AnalyzeResponse
from graph.graph_builder import build_graph
from rag.standards_embedder import vectorstore  # initializes ChromaDB on import

_graph = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _graph
    _ = vectorstore  # ensure embedder is initialized
    _graph = build_graph()
    yield


app = FastAPI(title="AI Tutoring System", lifespan=lifespan)


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest):
    initial_state = {
        "ptb_class": request.ptb_class,
        "subject": request.subject,
        "test_results": [t.model_dump() for t in request.test_results],
        "diagnosed_gaps": [],
        "aligned_standards": [],
        "sequenced_topics": [],
        "sourced_resources": [],
        "study_plan": {},
        "validation_result": {},
        "reasoning_trace": [],
        "iteration_count": 0,
        "error_message": None,
        "messages": [],
    }

    result = _graph.invoke(
        initial_state,
        config={"configurable": {"thread_id": str(uuid.uuid4())}},
    )

    if result.get("error_message"):
        return AnalyzeResponse(
            status="error",
            error_message=result["error_message"],
            reasoning_trace=result.get("reasoning_trace", []),
            diagnosed_gaps=result.get("diagnosed_gaps", []),
        )

    validation_score = result.get("validation_result", {}).get("score")

    return AnalyzeResponse(
        status="success",
        study_plan=result["study_plan"],
        reasoning_trace=result.get("reasoning_trace", []),
        validation_score=validation_score,
        diagnosed_gaps=result.get("diagnosed_gaps", []),
    )
