# AI Tutoring System — Plan V2 (Future Implementation)

> Build after V1 is stable and working end-to-end.
> V2 adds persistence, student management, and check-in tracking on top of the V1 core.

---

## What V2 Adds Over V1

| Feature | Description |
|---|---|
| Student profiles | Create and store named student records |
| Plan storage | Save generated plans to SQLite, retrieve later |
| Check-in submission | Tutor submits student answers to weekly questions |
| Check-in retrieval | Fetch saved check-in questions for a specific week |
| Performance tracking | Score check-ins, flag topics needing re-study |
| Plan adaptation | Re-run graph with check-in performance as additional input to adjust difficulty |

---

## New API Endpoints (V2)

| Method | Path | Description |
|---|---|---|
| `POST` | `/students` | Create a student profile |
| `GET` | `/students/{student_id}` | Get student info |
| `GET` | `/plans/{student_id}` | Retrieve latest stored plan for a student |
| `POST` | `/checkin` | Submit weekly check-in answers |
| `GET` | `/checkin/{plan_id}/{week}` | Get check-in questions for a specific week |

The existing `POST /analyze` from V1 is extended to accept an optional `student_id` — if provided, the generated plan is automatically saved to the DB.

---

## New Database Layer (V2)

Python built-in `sqlite3`, single file `db/database.py`. No ORM.

```python
import sqlite3, json, os
from pathlib import Path

DB_PATH = Path(os.getenv("SQLITE_DB_PATH", "./tutoring.db"))

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS students (
                id TEXT PRIMARY KEY,
                name TEXT,
                ptb_class INTEGER,
                subject TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS study_plans (
                id TEXT PRIMARY KEY,
                student_id TEXT REFERENCES students(id),
                plan_json TEXT,
                reasoning_trace TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS check_ins (
                id TEXT PRIMARY KEY,
                plan_id TEXT REFERENCES study_plans(id),
                week INTEGER,
                responses TEXT,
                performance_score REAL,
                created_at TEXT
            );
        """)
```

**CRUD helpers (all in the same file):**
```python
def save_student(student: dict) -> None: ...
def get_student(student_id: str) -> dict | None: ...
def save_plan(plan: dict) -> None: ...          # plan_json stored as JSON string
def get_latest_plan(student_id: str) -> dict | None: ...
def save_checkin(checkin: dict) -> None: ...
def get_checkin(plan_id: str, week: int) -> dict | None: ...
```

---

## New In-Memory Session Store (V2)

`memory/state_store.py` — global dict to hold active graph state between API calls (e.g. when adapting a plan after a check-in):

```python
_sessions: dict[str, dict] = {}   # keyed by student_id

def save_session(student_id: str, state: dict) -> None:
    _sessions[student_id] = state

def get_session(student_id: str) -> dict | None:
    return _sessions.get(student_id)

def clear_session(student_id: str) -> None:
    _sessions.pop(student_id, None)
```

---

## Extended GraphState (V2)

Add `student_id` to `TutoringState` (was omitted in V1):

```python
class TutoringState(TypedDict):
    student_id: str           # added in V2
    checkin_performance: Optional[List[dict]]  # added in V2 — from previous week
    # ... all V1 fields remain unchanged
```

---

## New Request/Response Schemas (V2 additions to api/schemas.py)

```python
class CreateStudentRequest(BaseModel):
    name: str
    ptb_class: int
    subject: str

class StudentResponse(BaseModel):
    student_id: str
    name: str
    ptb_class: int
    subject: str
    created_at: str

class AnalyzeRequest(BaseModel):         # V1 fields +
    student_id: Optional[str] = None     # if provided, plan is saved to DB

class CheckInSubmitRequest(BaseModel):
    plan_id: str
    week: int
    responses: List[dict]               # [{question: str, answer: str}]

class CheckInResponse(BaseModel):
    performance_score: float
    weak_topics: List[str]             # topics scoring below threshold
    recommendation: str                # LLM-generated follow-up advice
```

---

## Streamlit UI Additions (V2)

Two new pages added to the sidebar:

### Page 2 — Student Manager
- Create a new student (name, class, subject) → `POST /students`
- View list of existing students
- Click a student → see their stored plans
- "Load Plan" button → display existing plan without re-running the graph

### Page 3 — Weekly Check-In
- Select student from dropdown
- Select week (1–4)
- System fetches check-in questions from stored plan → `GET /checkin/{plan_id}/{week}`
- Tutor enters student answers for each question
- "Submit" → `POST /checkin` → system scores performance + shows weak topics
- Option to re-generate the remaining weeks based on performance

---

## New Files Added in V2

```
ai-tutoring-system/
├── db/
│   └── database.py         ← sqlite3 connection, init_db(), all CRUD functions
│
├── memory/
│   └── state_store.py      ← global in-memory session dict
│
└── api/
    └── schemas.py          ← extended with student + checkin schemas
```

---

## Environment Variables Added in V2 (.env additions)

```
SQLITE_DB_PATH=./tutoring.db
```

---

## Additional Agent (V2) — AdaptationAgent

When a check-in is submitted and weak topics are found, an optional 7th agent re-sequences the remaining weeks:

- **Input:** `study_plan`, `checkin_performance`, `weak_topics`
- **Output:** updated `study_plan` (remaining weeks re-weighted)
- **Approach:** LLM adjusts week assignments — adds more practice tasks for weak topics, reduces time on mastered ones.
- **Trigger:** `POST /checkin` response includes a flag `adaptation_available: true` when score < 60%.

---

## Additional PTB Curriculum Datasets (deferred from V1 MVP)

Add these JSON files to `rag/data/` using the same format as `ptb_mathematics.json`:

| File | Coverage |
|---|---|
| `ptb_physics.json` | PTB Class 9–12 Physics chapters |
| `ptb_chemistry.json` | PTB Class 9–12 Chemistry chapters |
| `ptb_biology.json` | PTB Class 9–12 Biology chapters |
| `ptb_english.json` | PTB Class 6–12 English chapters |
| `ptb_urdu.json` | PTB Class 6–12 Urdu chapters |
| `ptb_computer_science.json` | PTB Class 9–12 Computer Science chapters |

After adding, re-run: `python -c "import json, glob; [json.load(open(f, encoding='utf-8')) for f in glob.glob('rag/data/*.json')]; print('All valid')"`

---

## Build Order (V2 — incremental on top of V1)

| Step | Files | Note |
|---|---|---|
| 1 | `db/database.py` | sqlite3 tables + CRUD |
| 2 | `memory/state_store.py` | session store |
| 3 | `api/schemas.py` | extend with student + checkin models |
| 4 | `api/main.py` | add 5 new endpoints |
| 5 | `graph/state.py` | add `student_id`, `checkin_performance` fields |
| 6 | `agents/adaptation_agent.py` | new agent for plan re-calibration |
| 7 | `ui/app.py` | add Student Manager and Check-In pages |
