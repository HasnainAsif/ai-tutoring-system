# AI Tutoring System — V3 Build Checklist (Next.js frontend)

Converts the project to a monorepo with `backend/` (FastAPI + Streamlit) and `frontend/` (Next.js).
Streamlit stays in `backend/ui/` for demo use. Next.js is the main UI.

---

## STEP 1 — Monorepo restructure

- [ ] **1.1** Create `backend/` directory. Move into it:
  ```
  agents/  graph/  rag/  tools/  api/  ui/  tests/
  config.py  pyproject.toml  uv.lock  .python-version
  .env  .env.example  requirements.txt  chroma_db/
  ```
  All internal Python imports (`from graph.state import ...`) remain unchanged — they resolve relative to `backend/`.

- [ ] **1.2** Update `backend/api/main.py` — add CORS middleware so Next.js (port 3000) can call it:
  ```python
  from fastapi.middleware.cors import CORSMiddleware
  app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])
  ```

- [ ] **1.3** Add SSE streaming endpoint `POST /analyze/stream` to `backend/api/main.py`:
  - Uses `graph.astream_events(state, config, version="v2")` 
  - Returns `StreamingResponse(media_type="text/event-stream")`
  - On `on_chain_start` for any agent node → emit:
    ```
    data: {"type": "agent_start", "agent": "<node_name>"}
    ```
  - On `on_chain_end` for any agent node → emit:
    ```
    data: {"type": "agent_end", "agent": "<node_name>", "reasoning": "<last reasoning_trace entry>"}
    ```
    Extract reasoning from `event["data"]["output"].get("reasoning_trace", [])[-1]`
  - When graph finishes → emit:
    ```
    data: {"type": "done", "result": { ...AnalyzeResponse... }}
    ```
  - On curriculum error → emit:
    ```
    data: {"type": "error", "message": "..."}
    ```
  - Agent node names to track: `diagnostic_node`, `curriculum_node`, `sequencing_node`, `resource_agent_node`, `plan_generation_node`, `validator_node`
  - Keep existing `/analyze` (sync) endpoint unchanged

- [ ] **1.4** Update `backend/tests/walkthrough.ipynb` — fix sys.path to resolve from `backend/`:
  ```python
  sys.path.insert(0, os.path.abspath(".."))
  ```

- [ ] **1.5** Verify backend still runs from `backend/`:
  ```bash
  cd backend && uv run uvicorn api.main:app --port 8000
  cd backend && uv run streamlit run ui/app.py
  ```

---

## STEP 2 — Next.js app scaffold

- [ ] **2.1** Create Next.js app in `frontend/`:
  ```bash
  cd frontend && npx create-next-app@latest . --typescript --tailwind --app --no-src-dir --import-alias "@/*"
  ```

- [ ] **2.2** Add dependencies:
  ```bash
  npm install axios
  ```

- [ ] **2.3** Create `frontend/.env.local`:
  ```
  NEXT_PUBLIC_API_URL=http://localhost:8000
  ```

---

## STEP 3 — Types and API client

- [ ] **3.1** Create `frontend/lib/types.ts`:
  ```ts
  export interface TestResult { topic: string; score: number; max_score?: number }
  export interface DiagnosedGap { topic: string; score: number; severity: string; priority: number }
  export interface DailyTask { day: string; task: string; resource_url: string; duration_minutes: number }
  export interface Week { week: number; theme: string; topics: string[]; learning_objectives: string[]; daily_tasks: DailyTask[]; check_in_questions: string[] }
  export interface AnalyzeResponse {
    status: string; error_message?: string
    diagnosed_gaps: DiagnosedGap[]; study_plan?: { weeks: Week[] }
    reasoning_trace: string[]; validation_score?: number
    validation_issues: string[]; validation_suggestions: string[]
  }
  export type AgentStatus = "idle" | "working" | "done" | "error"
  export interface AgentState {
    name: string         // node name e.g. "diagnostic_node"
    displayName: string  // e.g. "Diagnostic Agent"
    status: AgentStatus
    reasoning?: string
  }
  export type StreamEvent =
    | { type: "agent_start"; agent: string }
    | { type: "agent_end"; agent: string; reasoning: string }
    | { type: "done"; result: AnalyzeResponse }
    | { type: "error"; message: string }
  ```

- [ ] **3.2** Create `frontend/lib/api.ts`:
  ```ts
  // Sync call — kept for Streamlit compatibility
  export async function analyze(ptb_class: number, subject: string, test_results: TestResult[]): Promise<AnalyzeResponse>

  // Streaming call — used by the main Next.js UI
  export function streamAnalyze(
    ptb_class: number, subject: string, test_results: TestResult[],
    onEvent: (event: StreamEvent) => void
  ): () => void  // returns abort function
  ```
  `streamAnalyze` uses `fetch` with a `ReadableStream` reader, parses each `data: {...}` SSE line, calls `onEvent` for each parsed event.

---

## STEP 4 — Hooks and components

### `frontend/hooks/useAgentStream.ts`

- [ ] **4.1** Manages:
  - `agents: AgentState[]` — all 6 agents, initialized as `"idle"`
  - `result: AnalyzeResponse | null`
  - `error: string | null`
  - `isStreaming: boolean`
- [ ] **4.2** On `agent_start` → set that agent's status to `"working"`
- [ ] **4.3** On `agent_end` → set status to `"done"`, store `reasoning`
- [ ] **4.4** On `done` → store `result`, set `isStreaming = false`
- [ ] **4.5** On `error` → store `error`, set last active agent to `"error"`, set `isStreaming = false`
- [ ] **4.6** `submit(ptb_class, subject, test_results)` — resets all agents to `"idle"`, calls `streamAnalyze`

Agent display order and names:
```
diagnostic_node       → "Diagnostic Agent"
curriculum_node       → "Curriculum Agent"
sequencing_node       → "Sequencing Agent"
resource_agent_node   → "Resource Agent"
plan_generation_node  → "Plan Generation Agent"
validator_node        → "Validator Agent"
```

---

### `frontend/components/AgentPipeline.tsx`

- [ ] **4.7** Left sidebar panel (~280px). Lists all 6 agents as cards in pipeline order.

  Each card shows:
  - Agent name
  - Status indicator:
    - `idle` → gray border, no badge
    - `working` → blue pulsing border (`border-blue-400 animate-pulse`), spinner icon
    - `done` → green border (`border-green-400`), checkmark; reasoning shown in a `<details>` that auto-opens
    - `error` → red border (`border-red-400`), error icon
  - Reasoning text (when `done`): inside `<details><summary>Reasoning</summary>...</details>`

---

### `frontend/components/InputForm.tsx`

- [ ] **4.8** Class/subject dropdowns, topic rows (add/remove), sample loader, submit button
  - Subjects: Mathematics, General Science, English, Urdu (all classes) + Physics, Chemistry, Biology, Computer Science (class ≥9 only)
  - 3 sample presets: Student 1, Student 2, Error Path
  - Submit calls `useAgentStream.submit()`

---

### `frontend/components/ResultsPanel.tsx`

- [ ] **4.9** Rendered only when `result` is non-null:
  - **GapBadges** — chips per gap, color-coded severity (red=severe, amber=moderate, yellow=mild)
  - **WeekCard** — one card per week: theme header, objectives, daily tasks table, check-in questions
  - **ValidationBanner** — green (passed) / amber (issues) with issues + suggestions

---

### `frontend/app/page.tsx`

- [ ] **4.10** Layout:
  ```
  <div class="flex h-screen">
    <AgentPipeline />          {/* left sidebar, fixed ~280px */}
    <main class="flex-1 overflow-y-auto">
      <InputForm />
      {result && <ResultsPanel />}
    </main>
  </div>
  ```
  Wire `useAgentStream` hook; pass state down to components as props.

---

## STEP 5 — README.md update

- [ ] **5.1** Update Setup and Run sections:
  ```bash
  # Backend
  cd backend && uv sync
  cp .env.example .env   # fill in keys

  # Frontend
  cd frontend && npm install
  ```

- [ ] **5.2** Run section:
  ```bash
  # Option A — FastAPI + Next.js (main)
  cd backend  && uv run uvicorn api.main:app --port 8000
  cd frontend && npm run dev         # http://localhost:3000

  # Option B — FastAPI + Streamlit (demo)
  cd backend && uv run uvicorn api.main:app --port 8000
  cd backend && uv run streamlit run ui/app.py   # http://localhost:8501
  ```

---

## STEP 6 — Verification

- [ ] **6.1** Submit Student 1 (Class 9, Mathematics):
  - Watch agent cards activate in order: Diagnostic → Curriculum → Sequencing → Resource → Plan Gen → Validator
  - Each card shows pulsing blue while active, green + reasoning when done
  - Results panel renders after final "done" event
- [ ] **6.2** Submit Student 2 (Class 7, General Science) — same flow, different agents
- [ ] **6.3** Error path — "Quantum Entanglement" score 30:
  - Diagnostic goes green, Curriculum goes red, no results panel shown
- [ ] **6.4** Streamlit still works from `backend/` unchanged
- [ ] **6.5** Walkthrough notebook runs from `backend/tests/`
