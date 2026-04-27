# AI Tutoring System — Plan V1 (Current Build)

## Context

A tutor enters a student's test results into a Streamlit UI. The system runs a LangGraph pipeline — 5 sequential agents plus N parallel resource agents (one per diagnosed topic) — and returns a personalized 4-week study plan with sourced free materials, weekly check-in questions, and topic sequencing reasoning. The tutor reads the plan on screen and copies/saves it manually.

**No student profiles. No database storage. No check-in submission. Pure generate-and-display.**

Curriculum: **Punjab Text Board (PTB) Pakistan, Class 6–12.**

---

## Technology Stack

| Layer               | Choice                                          | Version (27 Apr 2026) |
| ------------------- | ----------------------------------------------- | --------------------- |
| Agent orchestration | `langgraph` + `langgraph-checkpoint-sqlite`     | `1.1.9` / `3.0.3`     |
| LLM                 | `gpt-4o` via `langchain-openai`                 | `1.2.1`               |
| OpenAI SDK          | `openai`                                        | `2.32.0`              |
| Embeddings          | `text-embedding-3-small` via `langchain-openai` | same                  |
| LangChain core      | `langchain` + `langchain-community`             | `1.2.15` / `0.4.1`    |
| Vector store        | `chromadb` + `langchain-chroma`                 | `1.5.8` / `1.1.0`     |
| Web search          | `tavily-python` + `langchain-tavily`            | `0.7.23` / `0.2.18`   |
| Backend API         | `fastapi` + `uvicorn`                           | `0.136.1` / `0.46.0`  |
| Frontend            | `streamlit`                                     | `1.56.0`              |
| Config              | `python-dotenv`                                 | `1.2.2`               |

> `langgraph-checkpoint-sqlite` uses SQLite internally for graph checkpointing only — zero config needed from our side. No custom DB tables.

---

## requirements.txt

```
# LangGraph
langgraph==1.1.9
langgraph-checkpoint-sqlite==3.0.3

# LangChain
langchain==1.2.15
langchain-openai==1.2.1
langchain-community==0.4.1
langchain-chroma==1.1.0
langchain-tavily==0.2.18

# OpenAI SDK
openai==2.32.0

# Search
tavily-python==0.7.23

# Vector store
chromadb==1.5.8

# API
fastapi==0.136.1
uvicorn==0.46.0

# Frontend
streamlit==1.56.0

# Config
python-dotenv==1.2.2
```

---

## Project Structure

```
ai-tutoring-system/
├── requirements.txt
├── .env.example
├── .env                        (gitignored)
│
├── graph/
│   ├── state.py                ← TutoringState TypedDict
│   ├── graph_builder.py        ← StateGraph assembly + compile()
│   └── edges.py                ← fan_out_to_resource_agents (Send) + should_resequence (conditional)
│
├── agents/
│   ├── diagnostic_agent.py
│   ├── curriculum_agent.py
│   ├── sequencing_agent.py
│   ├── resource_agent.py
│   ├── plan_generation_agent.py
│   └── validator_agent.py
│
├── tools/
│   ├── tavily_search.py        ← TavilySearchResults wrapper
│   └── standards_lookup.py     ← Chroma retriever tool
│
├── rag/
│   ├── standards_embedder.py   ← load PTB JSON → embed → Chroma
│   ├── standards_retriever.py  ← query interface
│   └── data/
│       ├── ptb_mathematics.json
│       ├── ptb_physics.json
│       ├── ptb_chemistry.json
│       ├── ptb_biology.json
│       ├── ptb_english.json
│       ├── ptb_urdu.json
│       ├── ptb_computer_science.json
│       └── ptb_general_science.json
│
├── api/
│   ├── main.py                 ← FastAPI app (POST /analyze only)
│   └── schemas.py              ← Pydantic request/response models
│
└── ui/
    └── app.py                  ← Streamlit UI
```

---

## GraphState Schema (graph/state.py)

```python
from __future__ import annotations
import operator
from typing import Annotated, List, Dict, Optional, Any
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

class TestResult(TypedDict):
    topic: str
    score: float        # 0–100
    max_score: float

class DiagnosedGap(TypedDict):
    topic: str
    score: float
    severity: str       # "severe"(<40) | "moderate"(40–70) | "mild"(70–80)
    priority: int       # 1 = highest

class AlignedStandard(TypedDict):
    topic: str
    chapter_ref: str    # e.g. "PTB.MATH.9.CH3"
    chapter_title: str  # e.g. "Logarithms"
    learning_outcomes: List[str]
    subject: str
    ptb_class: int

class SequencedTopic(TypedDict):
    order: int
    topic: str
    chapter_ref: str
    prerequisites: List[str]
    estimated_hours: float
    week_assignment: int  # 1–4

class SourcedResource(TypedDict):
    topic: str
    title: str
    url: str
    source: str         # "Khan Academy" | "ilmkidunya" | "PTB" etc.
    resource_type: str  # "video" | "article" | "practice" | "textbook"

class TutoringState(TypedDict):
    ptb_class: int      # 6–12
    subject: str        # "mathematics" | "physics" | "chemistry" | "biology" | "english" | "urdu" | "computer_science" | "general_science"
    test_results: List[TestResult]
    diagnosed_gaps: List[DiagnosedGap]
    aligned_standards: List[AlignedStandard]
    sequenced_topics: List[SequencedTopic]
    sourced_resources: Annotated[List[SourcedResource], operator.add]  # reducer — parallel agents append
    study_plan: Dict[str, Any]        # 4-week plan JSON
    validation_result: Dict[str, Any] # {is_valid, score, issues}
    reasoning_trace: List[str]        # each agent appends one entry
    iteration_count: int              # validator loop guard (max 2)
    error_message: Optional[str]
    messages: Annotated[List[BaseMessage], add_messages]
```

---

## LangGraph Flow

```
START
  │
  ▼
[diagnostic_node]              — classify gaps: severe / moderate / mild
  │
  ▼
[curriculum_node]              — RAG query + score check + LLM verify
  │
  ├─[error_message set]────────────────────────────→ END
  │  (score < 0.70: return fallback error to UI)
  │
  └─[no error]─────────────────────────────────────┐
                                                    ▼
                                        [sequencing_node]   — prerequisite ordering + reasoning
                                                    │
                                    fan_out: Send API — one agent per topic
                                                    │
                          ┌─────────────────────────┼──────────────────────────┐
                          ▼                         ▼                          ▼
             [resource_agent: Topic 1]  [resource_agent: Topic 2]  [resource_agent: Topic N]
             (1–2 Tavily searches)      (1–2 Tavily searches)      (1–2 Tavily searches)
                          │                         │                          │
                          └─────────────────────────┴──────────────────────────┘
                                                    │
                                  merge via operator.add reducer
                                                    │
                                                    ▼
                                       [plan_generation_node]   — 4-week JSON plan + check-in questions
                                                    │
                                                    ▼
                                        [validator_node]        — quality check
                                                    │
                                   ├─[valid]──────────────────→ END
                                   └─[invalid, iter<2]────────→ [sequencing_node]
                                     [invalid, iter≥2]────────→ END  (best-effort plan)
```

**Three edge functions in graph/edges.py:**

```python
from langgraph.types import Send

# 1. After curriculum_node — stop pipeline if any topic failed to match
def check_curriculum_error(state: TutoringState) -> str:
    if state.get("error_message"):
        return "end"
    return "continue"

# 2. After sequencing_node — fan-out one resource agent per topic
def fan_out_to_resource_agents(state: TutoringState) -> list[Send]:
    return [
        Send("resource_agent_node", {
            "topic": topic,
            "ptb_class": state["ptb_class"],
            "subject": state["subject"],
        })
        for topic in state["sequenced_topics"]
    ]

# 3. After validator_node — loop back to sequencing or finish
def should_resequence(state: TutoringState) -> str:
    result = state.get("validation_result", {})
    if result.get("is_valid", True) or state.get("iteration_count", 0) >= 2:
        return "end"
    return "resequence"
```

---

## Agent Specifications

### 1. DiagnosticAgent

- **Input:** `ptb_class`, `subject`, `test_results`
- **Output:** `diagnosed_gaps`, appends to `reasoning_trace`
- **Approach:** `with_structured_output()` — compute mastery %, classify severity, rank by priority. Topics ≥ 80% excluded (no remediation needed).

### 2. CurriculumAlignmentAgent

- **Input:** `ptb_class`, `subject`, `diagnosed_gaps`
- **Output:** `aligned_standards`, appends to `reasoning_trace`; sets `error_message` on failure
- **Tool:** `standards_lookup` (Chroma over PTB JSON data)

**Internal logic per gap topic:**
```python
for each gap topic:
    docs_with_scores = vectorstore.similarity_search_with_score(topic, k=3)
    best_doc, best_score = docs_with_scores[0]

    if best_score < 0.70:
        # stop the pipeline — return error to UI
        return {
            "error_message": (
                f"Could not confidently match '{gap['topic']}' to any PTB "
                f"chapter (best score: {best_score:.2f}). "
                f"Please check the topic name and try again."
            )
        }

    # score OK — LLM verifies the match
    verified = llm.with_structured_output(VerifiedStandard).invoke(
        verification_prompt(gap["topic"], docs_with_scores)
    )
    aligned_standards.append(verified)
```

A conditional edge after this node checks `error_message`:
- **Set** → route to `END` immediately (rest of pipeline skipped)
- **Not set** → continue to `sequencing_node`

**`chapter_ref` format:** `PTB.{SUBJECT}.{CLASS}.CH{N}` — e.g., `PTB.MATH.9.CH3`

### 3. SequencingAgent

- **Input:** `aligned_standards`, `ptb_class`
- **Output:** `sequenced_topics`, appends to `reasoning_trace`
- **Approach:** LLM orders topics by PTB chapter sequence and prerequisite logic. Assigns each to a week. Generates plain-English reasoning: _"We cover Algebraic Expressions before Logarithms because logarithms require fluency with algebraic manipulation per PTB Class 9 syllabus."_

### 4. ResourceSourcingAgent (parallel — N instances via Send API)

One agent instance is spawned **per topic** by `fan_out_to_resource_agents`. All run simultaneously in parallel — if there are 5 topics, 5 agents search at the same time.

- **Input (per agent):** single `topic: SequencedTopic`, `ptb_class`, `subject`
- **Output (per agent):** list of `SourcedResource` appended to shared state via `operator.add` reducer
- **Approach per agent:** 1–2 focused Tavily queries for that one topic:
  - `"Khan Academy {topic} class {ptb_class} free exercises"`
  - `"ilmkidunya {subject} class {ptb_class} {topic} notes"`
  - Filter to free sources. Return max 2–3 results.
- **Tool:** `TavilySearchResults` (max_results=5)
- **Rate limit note:** keep to 1 Tavily call per agent during testing to preserve free-tier quota (1,000 searches/month)

### 5. PlanGenerationAgent

- **Input:** `sequenced_topics`, `sourced_resources`, `diagnosed_gaps`
- **Output:** `study_plan`
- **Plan JSON shape:**
  ```json
  {
    "ptb_class": 9,
    "subject": "mathematics",
    "total_weeks": 4,
    "weeks": [
      {
        "week": 1,
        "theme": "Algebraic Expressions — Foundations",
        "topics": ["Algebraic Expressions"],
        "daily_tasks": [
          {
            "day": "Monday",
            "task": "...",
            "resource_url": "...",
            "duration_min": 45
          }
        ],
        "check_in_questions": [
          "Simplify: 3x² + 2x - x² + 5x",
          "What is the degree of the polynomial 4x³ - 2x + 1?",
          "Factorize: x² - 9"
        ],
        "learning_objectives": ["..."]
      }
    ],
    "reasoning_summary": "We begin with Algebraic Expressions because..."
  }
  ```
  ~45 min/day, 5 days/week. Severe gaps in Week 1, advanced synthesis in Week 4.

### 6. ValidatorAgent

- **Input:** `study_plan`, `diagnosed_gaps`, `sequenced_topics`
- **Output:** `validation_result`, increments `iteration_count`
- **Checks:** all gaps covered, logical difficulty progression, ≥3 check-in questions per week, resources present for all topics.
- **Output:** `{is_valid: bool, score: float, issues: [str], suggestions: [str]}`

---

## RAG Pipeline

### PTB Curriculum JSON (hand-crafted, committed to repo)

PTB has no public API. Files are created manually from PTB textbook chapter listings (ptb.punjab.gov.pk) and committed to `rag/data/`.

**Format:**

```json
[
  {
    "chapter_ref": "PTB.MATH.6.CH1",
    "ptb_class": 6,
    "subject": "mathematics",
    "chapter_number": 1,
    "chapter_title": "Sets",
    "topics": ["Introduction to Sets", "Types of Sets", "Venn Diagrams"],
    "learning_outcomes": [
      "Define and identify sets using roster and set-builder notation",
      "Perform union, intersection, and difference of sets"
    ]
  }
]
```

**Subject coverage:**
| Subject | Classes | File |
|---|---|---|
| Mathematics | 6–12 | `ptb_mathematics.json` |
| General Science | 6–8 | `ptb_general_science.json` |
| Physics | 9–12 | `ptb_physics.json` |
| Chemistry | 9–12 | `ptb_chemistry.json` |
| Biology | 9–12 | `ptb_biology.json` |
| English | 6–12 | `ptb_english.json` |
| Urdu | 6–12 | `ptb_urdu.json` |
| Computer Science | 9–12 | `ptb_computer_science.json` |

### Embedding (rag/standards_embedder.py)

```python
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma.from_documents(docs, embeddings, collection_name="ptb_curriculum")
```

Runs once at startup (~10–20s). Lives in memory for the process lifetime.

### Retriever Tool (tools/standards_lookup.py)

```python
from langchain.tools.retriever import create_retriever_tool
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
standards_tool = create_retriever_tool(
    retriever, "standards_lookup",
    "Search Punjab Text Board curriculum chapters by topic and class"
)
```

---

## API

**Single endpoint only.**

| Method | Path       | Description                                        |
| ------ | ---------- | -------------------------------------------------- |
| `POST` | `/analyze` | Submit test results → run full graph → return plan |

**Request / Response (api/schemas.py):**

```python
class TestResultSchema(BaseModel):
    topic: str
    score: float
    max_score: float = 100.0

class AnalyzeRequest(BaseModel):
    ptb_class: int          # 6–12
    subject: str
    test_results: List[TestResultSchema]

class AnalyzeResponse(BaseModel):
    status: str             # "success" | "error"
    error_message: Optional[str] = None   # set when curriculum match fails (score < 0.70)
    study_plan: Optional[dict] = None     # None if status == "error"
    reasoning_trace: List[str] = []
    validation_score: Optional[float] = None
    diagnosed_gaps: List[dict] = []
```

---

## Streamlit UI

Single page, no sidebar navigation.

```
┌─────────────────────────────────────────┐
│  AI Tutoring System — Punjab Text Board │
├─────────────────────────────────────────┤
│  Class:   [Dropdown 6–12]               │
│  Subject: [Dropdown filtered by class]  │
│                                         │
│  Test Results:                          │
│  ┌──────────────────┬───────┐           │
│  │ Topic            │ Score │           │
│  ├──────────────────┼───────┤           │
│  │ [text input]     │ [num] │           │
│  │ [text input]     │ [num] │  [+ Add]  │
│  └──────────────────┴───────┘           │
│                                         │
│  [ Generate 4-Week Study Plan ]         │
└─────────────────────────────────────────┘

── On result (status == "error") ─────────

⚠ Could not confidently match 'logs' to any PTB chapter (best score: 0.51).
  Please check the topic name and try again.

── On result (status == "success") ───────

▶ Diagnosed Gaps  (collapsible)
  • Algebraic Expressions — Severe (28%)
  • Logarithms — Moderate (42%)

▶ Reasoning  (collapsible)
  "We cover Algebraic Expressions before Logarithms because..."

Week 1 ▼  Algebraic Expressions — Foundations
  Mon  45 min | Watch intro video  | [link]
  Tue  45 min | Practice problems  | [link]
  ...
  Check-in Questions (copy for end-of-week assessment):
    1. Simplify: 3x² + 2x - x² + 5x
    2. What is the degree of 4x³ - 2x + 1?
    3. Factorize: x² - 9

Week 2 ▼  ...
Week 3 ▼  ...
Week 4 ▼  ...
```

- Subject dropdown auto-filters by class (Physics/Chemistry/Biology/CS only for Class 9+)
- "Add row" button adds more topic/score input rows dynamically
- Spinner shown while graph runs (~20–40s)
- Check-in questions shown as plain text — tutor copies manually

---

## Environment Variables (.env.example)

```
OPENAI_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
```

---

## Build Order

| Step | Files                                                     | Note                                      |
| ---- | --------------------------------------------------------- | ----------------------------------------- |
| 1    | `requirements.txt`, `.env.example`                        | Foundation                                |
| 2    | `graph/state.py`                                          | All agents depend on it                   |
| 3    | `rag/data/ptb_*.json`                                     | Hand-craft PTB curriculum data (one-time) |
| 4    | `rag/standards_embedder.py`, `rag/standards_retriever.py` | RAG pipeline                              |
| 5    | `tools/standards_lookup.py`, `tools/tavily_search.py`     | Agent tools                               |
| 6    | `agents/diagnostic_agent.py`                              | First in chain                            |
| 7    | `agents/curriculum_agent.py`                              | Uses RAG tool                             |
| 8    | `agents/sequencing_agent.py`                              | Pure LLM reasoning                        |
| 9    | `agents/resource_agent.py`                                | Uses Tavily tool                          |
| 10   | `agents/plan_generation_agent.py`                         | Assembles plan                            |
| 11   | `agents/validator_agent.py`                               | Quality gate                              |
| 12   | `graph/edges.py`, `graph/graph_builder.py`                | fan_out Send edge + validator conditional edge |
| 13   | `api/schemas.py`, `api/main.py`                           | POST /analyze endpoint                    |
| 14   | `ui/app.py`                                               | Streamlit UI                              |

---

## Verification

**Step 1 — Test individual agents:**

```python
from graph.state import TutoringState
from agents.diagnostic_agent import diagnostic_node

state = TutoringState(
    ptb_class=9, subject="mathematics",
    test_results=[
        {"topic": "Algebraic Expressions", "score": 28, "max_score": 100},
        {"topic": "Logarithms", "score": 42, "max_score": 100},
        {"topic": "Geometry", "score": 85, "max_score": 100},
    ],
    ...
)
result = diagnostic_node(state)
assert len(result["diagnosed_gaps"]) == 2  # Geometry excluded (≥80%)
```

**Step 2 — Full graph end-to-end:**

```python
from graph.graph_builder import build_graph
graph = build_graph()
result = graph.invoke(state)
assert len(result["study_plan"]["weeks"]) == 4
assert len(result["reasoning_trace"]) >= 5
```

**Step 3 — API:**

```bash
uvicorn api.main:app --reload
# POST http://localhost:8000/analyze
```

**Step 4 — Streamlit:**

```bash
streamlit run ui/app.py
```

**Sample input:**

```json
{
  "ptb_class": 9,
  "subject": "mathematics",
  "test_results": [
    { "topic": "Algebraic Expressions", "score": 28, "max_score": 100 },
    { "topic": "Logarithms", "score": 42, "max_score": 100 },
    { "topic": "Linear Equations", "score": 65, "max_score": 100 },
    { "topic": "Geometry", "score": 81, "max_score": 100 }
  ]
}
```

Expected: 2 gaps diagnosed, PTB chapters mapped, Algebraic Expressions sequenced before Logarithms, resources from ilmkidunya + Khan Academy, 4-week plan with check-in questions per week.
