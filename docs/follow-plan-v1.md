# AI Tutoring System — V1 Build Checklist

Follow these steps in order. Check each item off as you complete it.

**Stack:** gpt-4o + text-embedding-3-small via `langchain-openai` · Chroma in-memory · Tavily search · sqlite3 (Python stdlib, no ORM) · FastAPI · Streamlit

---

## STEP 1 — Project Foundation

- [ ] **1.1** Create `requirements.txt` with pinned versions:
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

- [ ] **1.2** Create `.env.example`:
  ```
  OPENAI_API_KEY=your_openai_key_here
  TAVILY_API_KEY=your_tavily_key_here
  ```

- [ ] **1.3** Create `.env` (copy from `.env.example`, fill in real keys — already gitignored)

- [ ] **1.4** Run `pip install -r requirements.txt` — confirm no errors

- [ ] **1.5** Create folder skeleton with empty `__init__.py` in each:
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

- [ ] **2.1** Create `graph/state.py` with these TypedDicts:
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

- [ ] **2.2** Verify: `from graph.state import TutoringState` imports without errors

---

## STEP 3 — PTB Curriculum RAG Data

> `rag/data/ptb_mathematics.json` (Class 9) and `rag/data/ptb_general_science.json` (Class 7) already exist.
> Each file uses format: `chapter_ref`, `ptb_class`, `subject`, `chapter_number`, `chapter_title`, `prerequisite_chapters`, `topics`, `learning_outcomes`

- [ ] **3.1** Create `rag/data/ptb_physics.json` — PTB Class 9–12 Physics chapters

- [ ] **3.2** Create `rag/data/ptb_chemistry.json` — PTB Class 9–12 Chemistry chapters

- [ ] **3.3** Create `rag/data/ptb_biology.json` — PTB Class 9–12 Biology chapters

- [ ] **3.4** Create `rag/data/ptb_english.json` — PTB Class 6–12 English chapters

- [ ] **3.5** Create `rag/data/ptb_urdu.json` — PTB Class 6–12 Urdu chapters

- [ ] **3.6** Create `rag/data/ptb_computer_science.json` — PTB Class 9–12 Computer Science chapters

- [ ] **3.7** Validate all JSON files:
  ```bash
  python -c "import json, glob; [json.load(open(f)) for f in glob.glob('rag/data/*.json')]; print('All valid')"
  ```

---

## STEP 4 — RAG Pipeline

- [ ] **4.1** Create `rag/standards_embedder.py`:
  - Load all `rag/data/ptb_*.json` files
  - For each chapter, create a `Document`:
    - `page_content` = chapter title + topics + learning outcomes (joined as text)
    - `metadata` = `{chapter_ref, ptb_class, subject, chapter_title, prerequisite_chapters}`
  - Use `OpenAIEmbeddings(model="text-embedding-3-small")` — NOT HuggingFace
  - Build in-memory Chroma: `Chroma.from_documents(docs, embeddings, collection_name="ptb_curriculum")`
  - Export `vectorstore` as module-level singleton (initialized once at import time)

- [ ] **4.2** Create `rag/standards_retriever.py`:
  - Import `vectorstore` from `rag.standards_embedder`
  - Expose `query_curriculum(topic: str, k: int = 3) -> list` → calls `vectorstore.similarity_search_with_score(topic, k=k)`
  - Returns list of `(Document, float)` tuples

- [ ] **4.3** Verify RAG:
  ```python
  from rag.standards_retriever import query_curriculum
  results = query_curriculum("Logarithms", k=3)
  print(results[0])  # expect PTB.MATH.9.CH3 with score >= 0.70
  ```

---

## STEP 5 — Tools

- [ ] **5.1** Create `tools/standards_lookup.py`:
  - `retriever = vectorstore.as_retriever(search_kwargs={"k": 3})`
  - `standards_tool = create_retriever_tool(retriever, "standards_lookup", "Search Punjab Text Board curriculum chapters by topic and class")`
  - Export `standards_tool`

- [ ] **5.2** Create `tools/tavily_search.py`:
  - `tavily_tool = TavilySearchResults(max_results=5)` from `langchain_tavily`
  - Export `tavily_tool`

- [ ] **5.3** Quick import check: `from tools.tavily_search import tavily_tool` — no errors

---

## STEP 6 — DiagnosticAgent

- [ ] **6.1** Create `agents/diagnostic_agent.py`:
  - Function: `diagnostic_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model="gpt-4o")` with `with_structured_output(DiagnosticOutput)`
  - Logic: compute mastery % per topic → classify severity → exclude ≥80% → rank by priority (severe=1, moderate=2, mild=3)
  - Return: `{"diagnosed_gaps": [...], "reasoning_trace": state["reasoning_trace"] + [new_entry]}`

- [ ] **6.2** Test with STUDENT_1 (Class 9 Math, 7 topics):
  ```python
  from tests.sample_data import STUDENT_1
  from agents.diagnostic_agent import diagnostic_node
  result = diagnostic_node({**STUDENT_1, "diagnosed_gaps": [], "reasoning_trace": [], ...})
  assert len(result["diagnosed_gaps"]) == 5  # Sets + Real Numbers excluded (≥80%)
  ```

---

## STEP 7 — CurriculumAlignmentAgent

- [ ] **7.1** Create `agents/curriculum_agent.py`:
  - Function: `curriculum_node(state: TutoringState) -> dict`
  - For each gap topic:
    - `docs_with_scores = vectorstore.similarity_search_with_score(topic, k=3)`
    - `best_score = docs_with_scores[0][1]`
    - If `best_score < 0.70` → return `{"error_message": f"Could not confidently match '{topic}' to any PTB chapter (best score: {best_score:.2f}). Please check the topic name and try again."}`
    - If `best_score >= 0.70` → LLM confirms match using `ChatOpenAI(model="gpt-4o").with_structured_output(VerifiedStandard)`
  - Return: `{"aligned_standards": [...], "reasoning_trace": [...]}` on success

- [ ] **7.2** Test error path (score < 0.70):
  ```python
  result = curriculum_node({..., "diagnosed_gaps": [{"topic": "zzz_fake_topic", ...}]})
  assert result.get("error_message") is not None
  ```

- [ ] **7.3** Test success path with STUDENT_1 gaps — confirm `aligned_standards` has 5 entries

---

## STEP 8 — SequencingAgent

- [ ] **8.1** Create `agents/sequencing_agent.py`:
  - Function: `sequencing_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model="gpt-4o")` with `with_structured_output(SequencingOutput)`
  - Orders topics by PTB chapter prerequisites (use `prerequisite_chapters` from aligned metadata)
  - Assigns `week_assignment` 1–4: severe gaps in Week 1, advanced synthesis in Week 4
  - Generates plain-English reasoning per ordering decision, e.g. _"We cover Algebraic Expressions before Logarithms because logarithms require algebraic fluency per PTB Class 9 syllabus."_
  - Return: `{"sequenced_topics": [...], "reasoning_trace": [...]}`

- [ ] **8.2** Test: all topics have `week_assignment` in range 1–4, ordered by `order` field

---

## STEP 9 — ResourceSourcingAgent (parallel, one per topic)

- [ ] **9.1** Create `agents/resource_agent.py`:
  - Function: `resource_agent_node(state: dict) -> dict`
  - Input: `{"topic": SequencedTopic, "ptb_class": int, "subject": str}`
  - Run 1–2 Tavily searches for this one topic:
    - `"Khan Academy {topic} class {ptb_class} free"`
    - `"ilmkidunya {subject} class {ptb_class} {topic} notes"`
  - Return max 2–3 free resources: `{"sourced_resources": [SourcedResource, ...]}`
  - Note: `operator.add` reducer in state merges lists from all parallel instances

- [ ] **9.2** Test single agent call:
  ```python
  from agents.resource_agent import resource_agent_node
  result = resource_agent_node({"topic": {"topic": "Logarithms", "chapter_ref": "PTB.MATH.9.CH3", ...}, "ptb_class": 9, "subject": "mathematics"})
  assert len(result["sourced_resources"]) > 0
  ```

---

## STEP 10 — PlanGenerationAgent

- [ ] **10.1** Create `agents/plan_generation_agent.py`:
  - Function: `plan_generation_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model="gpt-4o")` with `with_structured_output(StudyPlan)`
  - Inputs used: `sequenced_topics`, `sourced_resources`, `diagnosed_gaps`
  - Build 4-week JSON plan. Each week has: `week`, `theme`, `topics`, `daily_tasks` (Mon–Fri, 45 min each with resource_url), `check_in_questions` (≥3), `learning_objectives`
  - Distribute: severe gaps → Week 1; synthesis → Week 4
  - Return: `{"study_plan": {...}}`

- [ ] **10.2** Test: `study_plan["weeks"]` has 4 entries, each week has ≥3 `check_in_questions`

---

## STEP 11 — ValidatorAgent

- [ ] **11.1** Create `agents/validator_agent.py`:
  - Function: `validator_node(state: TutoringState) -> dict`
  - LLM: `ChatOpenAI(model="gpt-4o")` with `with_structured_output(ValidationResult)`
  - Checks:
    1. All diagnosed gap topics appear somewhere in the plan
    2. Difficulty progresses logically (no Week 1 advanced topics)
    3. Each week has ≥3 check-in questions
    4. Resources present for all topics
  - Increment `iteration_count` by 1
  - Return: `{"validation_result": {"is_valid": bool, "score": float, "issues": [...], "suggestions": [...]}, "iteration_count": N+1}`

- [ ] **11.2** Test: a well-formed study plan returns `is_valid: True`

---

## STEP 12 — Graph Wiring

- [ ] **12.1** Create `graph/edges.py` with three functions:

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

- [ ] **12.2** Create `graph/graph_builder.py`:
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
  - Compile: `graph.compile(checkpointer=SqliteSaver.from_conn_string(":memory:"))`
  - Export `build_graph() -> CompiledGraph`

- [ ] **12.3** Test graph compiles:
  ```python
  from graph.graph_builder import build_graph
  g = build_graph()
  print(g.get_graph().draw_ascii())  # should show all nodes connected
  ```

---

## STEP 13 — API

- [ ] **13.1** Create `api/schemas.py`:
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

- [ ] **13.2** Create `api/main.py`:
  - `app = FastAPI()`
  - On startup (`@app.on_event("startup")`): initialize `vectorstore` (RAG embed), call `build_graph()` and store as global
  - `POST /analyze` handler:
    - Convert `AnalyzeRequest` → initial `TutoringState` dict
    - `result = graph.invoke(state, config={"configurable": {"thread_id": "session-1"}})`
    - If `result.get("error_message")` → return `AnalyzeResponse(status="error", error_message=...)`
    - Else → return `AnalyzeResponse(status="success", study_plan=result["study_plan"], ...)`

- [ ] **13.3** Start and test API:
  ```bash
  uvicorn api.main:app --reload
  # Open http://localhost:8000/docs
  # POST /analyze with STUDENT_1 data from tests/sample_data.py
  ```
  - Confirm: `status: "success"`, `study_plan.weeks` has 4 entries

---

## STEP 14 — Streamlit UI

- [ ] **14.1** Create `ui/app.py`:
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

- [ ] **14.2** Run and test UI:
  ```bash
  streamlit run ui/app.py
  ```
  - Enter Class 9, Mathematics, STUDENT_1 test results → Generate → plan renders
  - Enter unknown topic → verify `st.warning` error appears

---

## STEP 15 — End-to-End Verification

- [ ] **15.1** Full pipeline — STUDENT_1 (Class 9 Mathematics):
  - Input: Logarithms 22%, Algebraic Expressions 35%, Linear Equations 48%, Matrices 61%, Ratio and Proportion 74%, Sets 82%, Real Numbers 91%
  - Expected: 5 gaps diagnosed · 5 PTB chapters mapped · Algebraic Expressions sequenced before Logarithms · 5 parallel resource agents run · 4-week plan generated · validator passes

- [ ] **15.2** Full pipeline — STUDENT_2 (Class 7 General Science):
  - Input: Electricity and Magnetism 30%, Atoms and Molecules 44%, Acids Bases and Salts 58%, Human Digestive System 71%, Plant Kingdom 80%, The Atmosphere 88%
  - Expected: 4 gaps diagnosed · correct PTB.GSCI.7.CH* refs mapped · prerequisite ordering respected · 4-week plan generated

- [ ] **15.3** Error path test:
  - Input topic: `"Quantum Entanglement"` with score 30
  - Expected: `status: "error"`, `error_message` contains "Could not confidently match"

- [ ] **15.4** Confirm `reasoning_trace` has ≥5 entries (diagnostic + curriculum + sequencing + plan + validator)

- [ ] **15.5** Confirm each week has ≥3 check-in questions
