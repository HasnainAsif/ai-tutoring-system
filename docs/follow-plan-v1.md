# AI Tutoring System — V1 Build Checklist

Follow these steps in order. Check each item off as you complete it.

**Stack:** gpt-4o-mini + text-embedding-3-small via `langchain-openai` · Chroma persistent · Tavily search · sqlite3 (Python stdlib, no ORM) · FastAPI · Streamlit

> **Model config:** All model names are defined in `config.py` as per-agent constants (`DIAGNOSTIC_MODEL`, `CURRICULUM_MODEL`, `SEQUENCING_MODEL`, `RESOURCE_MODEL`, `PLAN_GENERATION_MODEL`, `VALIDATOR_MODEL`, `EMBEDDING_MODEL`). Each agent imports its own constant — change one without affecting others.

> **Verification notebook:** `tests/walkthrough.ipynb` — interactive source of truth for manually validating each step. Purpose: lets you run the pipeline step-by-step, see real outputs at each stage, and understand the data flow from test results → diagnosed gaps → aligned standards → sequenced topics → study plan. Each step's verification code lives in its own cell, preceded by a markdown cell with a short title (e.g. `## Step 4.3 — RAG Retrieval`). Every code cell should be self-contained and runnable top to bottom. Run cells in order to trace the full pipeline end to end.

---

## STEP 1 — Project Foundation

- [x] **1.1** Create `requirements.txt` with pinned versions:
  ```
  langgraph==1.1.9
  langgraph-checkpoint-sqlite==3.0.3
  langchain==1.2.15
  langchain-openai==1.2.1
  langchain-community==0.4.1
  langchain-chroma==1.1.0
  langchain-tavily==0.2.18
  openai==2.32.0
  tavily-python==0.7.23
  chromadb==1.5.8
  fastapi==0.136.1
  uvicorn==0.46.0
  streamlit==1.56.0
  python-dotenv==1.2.2
  ```

- [x] **1.2** Create `.env.example`:
  ```
  OPENAI_API_KEY=your_openai_key_here
  TAVILY_API_KEY=your_tavily_key_here
  ```

- [x] **1.3** Create `.env` (copy from `.env.example`, fill in real keys — already gitignored)

- [x] **1.4** Run `pip install -r requirements.txt` — confirm no errors

- [x] **1.5** Create folder skeleton with empty `__init__.py` in each:
  ```
  graph/
  agents/
  tools/
  rag/
  rag/data/
  api/
  ui/
  tests/
  ```

---

## STEP 2 — Graph State

- [x] **2.1** Create `graph/state.py` with these TypedDicts:
  - `TestResult` — `topic: str`, `score: float`, `max_score: float`
  - `DiagnosedGap` — `topic`, `score`, `severity` (`"severe"` <40% / `"moderate"` 40–70% / `"mild"` 70–80%), `priority: int`
  - `AlignedStandard` — `topic`, `chapter_ref` (e.g. `PTB.MATH.9.CH3`), `chapter_title`, `learning_outcomes: List[str]`, `subject`, `ptb_class`
  - `SequencedTopic` — `order`, `topic`, `chapter_ref`, `prerequisites: List[str]`, `estimated_hours`, `week_assignment` (1–4)
  - `SourcedResource` — `topic`, `title`, `url`, `source`, `resource_type`
  - `TutoringState` (main graph state):
    - `ptb_class: int`
    - `subject: str`
    - `test_results: List[TestResult]`
    - `diagnosed_gaps: List[DiagnosedGap]`
    - `aligned_standards: List[AlignedStandard]`
    - `sequenced_topics: List[SequencedTopic]`
    - `sourced_resources: Annotated[List[SourcedResource], operator.add]` ← reducer for parallel agents
    - `study_plan: Dict[str, Any]`
    - `validation_result: Dict[str, Any]`
    - `reasoning_trace: List[str]`
    - `iteration_count: int`
    - `error_message: Optional[str]`
    - `messages: Annotated[List[BaseMessage], add_messages]`

- [x] **2.2** Verify: `from graph.state import TutoringState` imports without errors

---

## STEP 3 — PTB Curriculum RAG Data

> `rag/data/ptb_mathematics.json` (Class 9) and `rag/data/ptb_general_science.json` (Class 7) already exist.
> Each file uses format: `chapter_ref`, `ptb_class`, `subject`, `chapter_number`, `chapter_title`, `prerequisite_chapters`, `topics`, `learning_outcomes`

- ~~**3.1–3.6** Additional subjects (Physics, Chemistry, Biology, English, Urdu, CS)~~ → moved to `plan-v2.md` (post-MVP)

- [x] **3.7** Validate all JSON files — `ptb_mathematics.json` and `ptb_general_science.json` both valid

---

## STEP 4 — RAG Pipeline

- [x] **4.1** Create `rag/standards_embedder.py`:
  - Load all `rag/data/ptb_*.json` files
  - For each chapter, create a `Document`:
    - `page_content` = chapter title + topics + learning outcomes (joined as text)
    - `metadata` = `{chapter_ref, ptb_class, subject, chapter_title, prerequisite_chapters}`
  - Use `OpenAIEmbeddings(model=EMBEDDING_MODEL)` from `config.py` — NOT HuggingFace
  - Use **persistent** Chroma: `persist_directory="./chroma_db"`, `collection_name="ptb_curriculum"`
  - On startup: load existing collection if it exists, build and persist only if it doesn't
  - Export `vectorstore` as module-level singleton (initialized once at import time)

- [x] **4.2** Create `rag/standards_retriever.py`:
  - Import `vectorstore` from `rag.standards_embedder`
  - Expose `query_curriculum(topic: str, k: int = 3, ptb_class: int = None, subject: str = None) -> list`
  - If `ptb_class` and `subject` provided → apply ChromaDB `where` filter: `{"ptb_class": ptb_class, "subject": subject}`
  - Calls `vectorstore.similarity_search_with_score(topic, k=k, filter=...)` → returns list of `(Document, float)` tuples

- [x] **4.3** Verify RAG:
  ```python
  from rag.standards_retriever import query_curriculum
  # Smoke test — no filter, just confirm semantic search works
  results = query_curriculum("Logarithms", k=3)
  print(results[0])  # expect PTB.MATH.9.CH3 with score >= 0.70
  # Filtered test — confirm class/subject filter works
  results = query_curriculum("Logarithms", k=3, ptb_class=9, subject="mathematics")
  print(results[0])  # same result, but scoped to class 9 math only
  ```

---

## STEP 5 — Tools

- [x] **5.1** Create `tools/standards_lookup.py`:
  - Build a filtered retriever with class and subject: `vectorstore.as_retriever(search_kwargs={"k": 3, "filter": {"$and": [{"ptb_class": ptb_class}, {"subject": subject}]}})`
  - Wrap with `create_retriever_tool(retriever, "standards_lookup", "Search Punjab Text Board curriculum chapters by topic, class and subject")`
  - Export `get_standards_tool(ptb_class: int, subject: str)` — returns a configured tool instance
  - **⚑ FLAG:** This tool wraps the same ChromaDB vectorstore as `query_curriculum` in `rag/standards_retriever.py`. Difference: `query_curriculum` is a plain Python function (called directly in agent code), `standards_tool` is a LangChain tool (bindable to an LLM via `bind_tools()`). If agents call `query_curriculum` directly (as in Step 7), this tool may be redundant. Decide per agent in future steps whether to use the tool or the direct function.

- [x] **5.2** Create `tools/tavily_search.py`:
  - `tavily_tool = TavilySearch(max_results=5)` from `langchain_tavily`
  - Export `tavily_tool`

- [x] **5.3** Quick import check: `from tools.tavily_search import tavily_tool` — no errors

---

## STEP 6 — DiagnosticAgent

- [x] **6.1** Create `agents/diagnostic_agent.py`:
  - Function: `diagnostic_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model=DIAGNOSTIC_MODEL)` from `config.py` with `with_structured_output(DiagnosticOutput)`
  - Logic: compute mastery % per topic → classify severity → exclude ≥80% → rank by priority (severe=1, moderate=2, mild=3)
  - Return: `{"diagnosed_gaps": [...], "reasoning_trace": state["reasoning_trace"] + [new_entry]}`

- [x] **6.2** Add cell to `tests/walkthrough.ipynb` § *Step 6 — DiagnosticAgent*
  - Run `diagnostic_node` with STUDENT_1, print each diagnosed gap with its severity and priority

---

## STEP 7 — CurriculumAlignmentAgent

- [x] **7.1** Create `agents/curriculum_agent.py`:
  - Function: `curriculum_node(state: TutoringState) -> dict`
  - For each gap topic:
    - `docs_with_scores = query_curriculum(topic, k=3, ptb_class=state["ptb_class"], subject=state["subject"])`
    - `best_score = docs_with_scores[0][1]`
    - Chroma returns L2 distances (lower = more similar). Threshold: `MATCH_THRESHOLD = 1.0`
    - If `best_score > MATCH_THRESHOLD` → return `{"error_message": f"Could not confidently match '{topic}' to any PTB chapter (best L2 distance: {best_score:.2f}). Please check the topic name and try again."}`
    - If `best_score <= MATCH_THRESHOLD` → LLM confirms match using `ChatOpenAI(model=CURRICULUM_MODEL).with_structured_output(VerifiedStandard)`
  - Return: `{"aligned_standards": [...], "reasoning_trace": [...]}` on success

- [x] **7.2** Add cell to `tests/walkthrough.ipynb` § *Step 7 — CurriculumAlignmentAgent*
  - Run with STUDENT_1 gaps, print each aligned standard (topic → chapter_ref → chapter_title)
  - Run with a fake topic (e.g. `"zzz_unknown"`), print the error message returned

- [x] **7.3** Run with STUDENT_1 — print all 5 aligned standards with learning outcomes

---

## STEP 8 — SequencingAgent

- [x] **8.1** Create `agents/sequencing_agent.py`:
  - Function: `sequencing_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model=SEQUENCING_MODEL)` from `config.py` with `with_structured_output(SequencingOutput)`
  - Orders topics by PTB chapter prerequisites (use `prerequisite_chapters` from aligned metadata)
  - Assigns `week_assignment` 1–4: severe gaps in Week 1, advanced synthesis in Week 4
  - Generates plain-English reasoning per ordering decision, e.g. _"We cover Algebraic Expressions before Logarithms because logarithms require algebraic fluency per PTB Class 9 syllabus."_
  - Return: `{"sequenced_topics": [...], "reasoning_trace": [...]}`

- [x] **8.2** Add cell to `tests/walkthrough.ipynb` § *Step 8 — SequencingAgent*
  - Print each sequenced topic: order, topic, week_assignment, prerequisites, reasoning

---

## STEP 9 — ResourceSourcingAgent (parallel, one per topic)

- [x] **9.1** Create `agents/resource_agent.py`:
  - Function: `resource_agent_node(state: dict) -> dict`
  - Input: `{"topic": SequencedTopic, "ptb_class": int, "subject": str}`
  - Run 1–2 Tavily searches for this one topic:
    - `"Khan Academy {topic} class {ptb_class} free"`
    - `"ilmkidunya {subject} class {ptb_class} {topic} notes"`
  - Return max 2–3 free resources: `{"sourced_resources": [SourcedResource, ...]}`
  - Note: `operator.add` reducer in state merges lists from all parallel instances

- [x] **9.2** Add cell to `tests/walkthrough.ipynb` § *Step 9 — ResourceSourcingAgent*
  - Run for topic "Logarithms" (class 9, mathematics), print each sourced resource: title, url, source

---

## STEP 10 — PlanGenerationAgent

- [x] **10.1** Create `agents/plan_generation_agent.py`:
  - Function: `plan_generation_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model=PLAN_GENERATION_MODEL)` from `config.py` with `with_structured_output(StudyPlan)`
  - Inputs used: `sequenced_topics`, `sourced_resources`, `diagnosed_gaps`
  - Build 4-week JSON plan. Each week has: `week`, `theme`, `topics`, `daily_tasks` (Mon–Fri, 45 min each with resource_url), `check_in_questions` (≥3), `learning_objectives`
  - Distribute: severe gaps → Week 1; synthesis → Week 4
  - Return: `{"study_plan": {...}}`

- [x] **10.2** Add cell to `tests/walkthrough.ipynb` § *Step 10 — PlanGenerationAgent*
  - Print each week: theme, topics, daily tasks (day + task + resource), check-in questions

---

## STEP 11 — ValidatorAgent

- [x] **11.1** Create `agents/validator_agent.py`:
  - Function: `validator_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model=VALIDATOR_MODEL)` from `config.py` with `with_structured_output(ValidationResult)`
  - Checks:
    1. All diagnosed gap topics appear somewhere in the plan
    2. Difficulty progresses logically (no Week 1 advanced topics)
    3. Each week has ≥3 check-in questions
    4. Resources present for all topics
  - Increment `iteration_count` by 1
  - Return: `{"validation_result": {"is_valid": bool, "score": float, "issues": [...], "suggestions": [...]}, "iteration_count": N+1}`

- [x] **11.2** Add cell to `tests/walkthrough.ipynb` § *Step 11 — ValidatorAgent*
  - Print validation result: is_valid, score, any issues or suggestions

---

## STEP 12 — Graph Wiring

- [x] **12.1** Create `graph/edges.py` with three functions:

  ```python
  from langgraph.types import Send
  from graph.state import TutoringState

  def check_curriculum_error(state: TutoringState) -> str:
      return "end" if state.get("error_message") else "continue"

  def fan_out_to_resource_agents(state: TutoringState) -> list[Send]:
      return [
          Send("resource_agent_node", {
              "topic": topic,
              "ptb_class": state["ptb_class"],
              "subject": state["subject"],
          })
          for topic in state["sequenced_topics"]
      ]

  def should_resequence(state: TutoringState) -> str:
      result = state.get("validation_result", {})
      if result.get("is_valid", True) or state.get("iteration_count", 0) >= 2:
          return "end"
      return "resequence"
  ```

- [x] **12.2** Create `graph/graph_builder.py`:
  - `from langgraph.graph import StateGraph, START, END`
  - `from langgraph.checkpoint.sqlite import SqliteSaver`
  - Add all 6 nodes
  - Wire edges:
    - `START → diagnostic_node → curriculum_node`
    - Conditional after `curriculum_node`: `check_curriculum_error` → `{"end": END, "continue": "sequencing_node"}`
    - Conditional after `sequencing_node`: `fan_out_to_resource_agents` (Send API)
    - `resource_agent_node → plan_generation_node`
    - `plan_generation_node → validator_node`
    - Conditional after `validator_node`: `should_resequence` → `{"end": END, "resequence": "sequencing_node"}`
  - Compile: `graph.compile(checkpointer=MemorySaver())`
  - Export `build_graph() -> CompiledGraph`

- [x] **12.3** Add cell to `tests/walkthrough.ipynb` § *Step 12 — Graph Wiring*
  - Build the graph, print ASCII diagram showing all nodes and edges connected

---

## STEP 13 — API

- [x] **13.1** Create `api/schemas.py`:
  ```python
  class TestResultSchema(BaseModel):
      topic: str
      score: float
      max_score: float = 100.0

  class AnalyzeRequest(BaseModel):
      ptb_class: int        # 6–12
      subject: str
      test_results: List[TestResultSchema]

  class AnalyzeResponse(BaseModel):
      status: str                          # "success" | "error"
      error_message: Optional[str] = None
      study_plan: Optional[dict] = None
      reasoning_trace: List[str] = []
      validation_score: Optional[float] = None
      diagnosed_gaps: List[dict] = []
  ```

- [x] **13.2** Create `api/main.py`:
  - `app = FastAPI()`
  - On startup (`@app.on_event("startup")`): initialize `vectorstore` (RAG embed), call `build_graph()` and store as global
  - `POST /analyze` handler:
    - Convert `AnalyzeRequest` → initial `TutoringState` dict
    - `result = graph.invoke(state, config={"configurable": {"thread_id": "session-1"}})`
    - If `result.get("error_message")` → return `AnalyzeResponse(status="error", error_message=...)`
    - Else → return `AnalyzeResponse(status="success", study_plan=result["study_plan"], ...)`

- [x] **13.3** Start and test API:
  ```bash
  uvicorn api.main:app --reload
  # Open http://localhost:8000/docs
  # POST /analyze with STUDENT_1 data from tests/sample_data.py
  ```
  - Confirm: `status: "success"`, `study_plan.weeks` has 4 entries

- [x] **13.4** Add cell to `tests/walkthrough.ipynb` § *Step 13 — Full Graph Invocation*
  - Invoke `build_graph()` with STUDENT_1, print gaps, standards, topics, resources, plan weeks, validation score, iteration count, and full reasoning trace

---

## STEP 14 — Streamlit UI

- [x] **14.1** Create `ui/app.py`:
  - Title: `"AI Tutoring System — Punjab Text Board"`
  - `st.selectbox("Class", [6,7,8,9,10,11,12])`
  - `st.selectbox("Subject", ...)` — filter by class (Physics/Chemistry/Biology/CS only for class ≥9)
  - Dynamic topic/score rows using `st.session_state` + "Add topic" button
  - "Generate 4-Week Study Plan" button → POST `http://localhost:8000/analyze` with `requests` → `st.spinner("Generating plan...")`
  - **Error result** (`status == "error"`): `st.warning(response["error_message"])`
  - **Success result** (`status == "success"`):
    - `st.expander("Diagnosed Gaps")` → list with severity
    - `st.expander("Reasoning")` → reasoning trace
    - 4 week sections as `st.expander(f"Week {n} — {theme}")`:
      - Daily tasks as a table (Day | Task | Resource | Duration)
      - Check-in questions as numbered list (plain text, tutor copies manually)

- [x] **14.2** Run and test UI:
  ```bash
  streamlit run ui/app.py
  ```
  - Enter Class 9, Mathematics, STUDENT_1 test results → Generate → plan renders
  - Enter unknown topic → verify `st.warning` error appears

---

## STEP 15 — End-to-End Verification

- [x] **15.1** Full pipeline — STUDENT_1 (Class 9 Mathematics):
  - Input: Logarithms 22%, Algebraic Expressions 35%, Linear Equations 48%, Matrices 61%, Ratio and Proportion 74%, Sets 82%, Real Numbers 91%
  - Expected: 5 gaps diagnosed · 5 PTB chapters mapped · Algebraic Expressions sequenced before Logarithms · 5 parallel resource agents run · 4-week plan generated · validator passes

- [x] **15.2** Full pipeline — STUDENT_2 (Class 7 General Science):
  - Input: Electricity and Magnetism 30%, Atoms and Molecules 44%, Acids Bases and Salts 58%, Human Digestive System 71%, Plant Kingdom 80%, The Atmosphere 88%
  - Expected: 4 gaps diagnosed · correct PTB.GSCI.7.CH* refs mapped · prerequisite ordering respected · 4-week plan generated

- [x] **15.3** Error path test:
  - Input topic: `"Quantum Entanglement"` with score 30
  - Expected: `status: "error"`, `error_message` contains "Could not confidently match"

- [x] **15.4** Confirm `reasoning_trace` has ≥5 entries (diagnostic + curriculum + sequencing + plan + validator)

- [x] **15.5** Confirm each week has ≥3 check-in questions
