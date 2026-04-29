# AI Tutoring System — Punjab Text Board

Generates a personalized 4-week study plan for students (grades 6–12) based on test results. Aligns weak topics to PTB curriculum chapters, sequences by prerequisites, sources free online resources, and validates the plan.

---

## Architecture

```
Streamlit UI  ──POST /analyze──►  FastAPI
                                      │
                              LangGraph Pipeline
                                      │
                    ┌─────────────────▼──────────────────┐
                    │  DiagnosticAgent                    │
                    │    ↓ diagnosed_gaps                 │
                    │  CurriculumAlignmentAgent (RAG)     │
                    │    ↓ aligned_standards              │
                    │  SequencingAgent                    │
                    │    ↓ sequenced_topics (fan-out)     │
                    │  ResourceAgent × N  (parallel)      │
                    │    ↓ sourced_resources (merged)     │
                    │  PlanGenerationAgent                │
                    │    ↓ study_plan                     │
                    │  ValidatorAgent ──► resequence?     │
                    └─────────────────────────────────────┘
                                      │
                         ChromaDB  ·  Tavily Search
```

**Stack:** LangGraph · LangChain · OpenAI gpt-4o-mini · ChromaDB · FastAPI · Streamlit

---

## Setup

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd ai-tutoring-system

# 2. Install uv (if not already installed)
pip install uv

# 3. Create virtual environment and install dependencies
uv sync

# 4. Copy env file and fill in API keys
cp .env.example .env
```

Edit `.env`:
```
OPENAI_API_KEY=your_openai_key
TAVILY_API_KEY=your_tavily_key
USE_TAVILY=False          # set True to use real Tavily search
```

---

## Run

Open two terminals from the project root:

**Terminal 1 — API**
```bash
uv run uvicorn api.main:app --port 8000
```

**Terminal 2 — UI**
```bash
uv run streamlit run ui/app.py
```

Open `http://localhost:8501` in your browser.

---

## Sample Inputs

### Student 1 — Class 9, Mathematics

| Topic | Score |
|---|---|
| Logarithms | 22 |
| Algebraic Expressions | 35 |
| Linear Equations | 48 |
| Matrices | 61 |
| Ratio and Proportion | 74 |
| Sets | 82 |
| Real Numbers | 91 |

Expected: 5 gaps diagnosed · Algebraic Expressions sequenced before Logarithms · 4-week plan

---

### Student 2 — Class 7, General Science

| Topic | Score |
|---|---|
| Electricity and Magnetism | 30 |
| Atoms and Molecules | 44 |
| Acids, Bases and Salts | 58 |
| Human Digestive System | 71 |
| Plant Kingdom | 80 |
| The Atmosphere | 88 |

Expected: 4 gaps diagnosed · PTB.GSCI.7.CH* chapters mapped · 4-week plan

---

### Error Path

| Topic | Score |
|---|---|
| Quantum Entanglement | 30 |

Expected: warning — "Could not confidently match 'Quantum Entanglement' to any PTB chapter"

---

## API

Swagger docs available at `http://localhost:8000/docs`

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "ptb_class": 9,
    "subject": "mathematics",
    "test_results": [
      {"topic": "Logarithms", "score": 22},
      {"topic": "Algebraic Expressions", "score": 35},
      {"topic": "Linear Equations", "score": 48}
    ]
  }'
```
