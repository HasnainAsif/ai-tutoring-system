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

- [ ] **1.3** Update `backend/tests/walkthrough.ipynb` — fix sys.path to resolve from `backend/`:
  ```python
  sys.path.insert(0, os.path.abspath(".."))  # already correct if run from backend/tests/
  ```

- [ ] **1.4** Verify backend still runs from `backend/`:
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

- [ ] **3.1** Create `frontend/lib/types.ts` — mirror FastAPI schemas:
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
  ```

- [ ] **3.2** Create `frontend/lib/api.ts`:
  ```ts
  export async function analyze(ptb_class: number, subject: string, test_results: TestResult[]): Promise<AnalyzeResponse>
  ```

---

## STEP 4 — UI pages and components

Single page app at `frontend/app/page.tsx`. Components in `frontend/components/`.

- [ ] **4.1** `components/InputForm.tsx` — class/subject dropdowns, topic rows (add/remove), sample loader, submit button
  - Subjects: Mathematics, General Science, English, Urdu (all classes) + Physics, Chemistry, Biology, Computer Science (class ≥9 only)
  - 3 sample presets matching Streamlit (Student 1, Student 2, Error Path)

- [ ] **4.2** `components/ResultsPanel.tsx` — rendered after successful response:
  - **GapBadges** — chips per gap with color-coded severity (red=severe, amber=moderate, yellow=mild)
  - **WeekCard** — one card per week: theme header, objectives list, daily tasks table, check-in questions
  - **ValidationBanner** — green (passed) / amber (issues) with issues + suggestions listed

- [ ] **4.3** `app/page.tsx` — wire InputForm + ResultsPanel with loading state and error display

- [ ] **4.4** Style goals (Tailwind): clean card-based layout, progress indicator during generation (~60s), responsive

---

## STEP 5 — README.md update

- [ ] **5.1** Update Setup and Run sections to reflect monorepo paths:
  ```bash
  # Backend
  cd backend && uv sync
  cp .env.example .env   # fill in keys

  # Frontend
  cd frontend && npm install
  ```

- [ ] **5.2** Run section — three options:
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

- [ ] **6.1** Next.js UI — load Student 1 sample, submit, confirm plan renders with 4 week cards
- [ ] **6.2** Error path — Quantum Entanglement → error banner shown
- [ ] **6.3** Streamlit still works from `backend/` unchanged
- [ ] **6.4** Walkthrough notebook runs from `backend/tests/`
