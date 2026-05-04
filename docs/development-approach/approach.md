# Development Approach — AI Tutoring System

A structured, AI-assisted methodology for building a production-grade Agentic AI application from scratch.

---

## The Core Idea

**Plan first. Execute step-by-step. Verify every increment.**

Do not write a single line of application code before the architecture is agreed upon. Do not move to the next step until the current one is verified.

---

## Phase 1 — Requirements & Architecture (Session 1)

**Goal:** Understand the problem deeply before touching code.

### What we did

1. **Captured business requirements** verbatim from the client brief into `AGENTS.md`
2. **Challenged the initial plan** — the first suggested stack (Redis, PostgreSQL, Celery, Docker) was over-engineered for an MVP. We simplified to: sqlite3, Chroma, Streamlit, no deployment infrastructure.
3. **Made explicit technology decisions**, each with a reason:
   - `langchain-openai` (not Anthropic) — client's existing OpenAI key
   - `text-embedding-3-small` — cost-effective, sufficient for RAG
   - `gpt-4o-mini` — good quality/cost balance for 6 LLM agents
   - `sqlite3` stdlib — no ORM complexity needed for V1
   - Persistent ChromaDB — avoid re-embedding on every restart
4. **Designed the multi-agent pipeline** with LangGraph:
   - DiagnosticAgent → CurriculumAlignmentAgent → SequencingAgent → N×ResourceAgents (parallel) → PlanGenerationAgent → ValidatorAgent
   - Parallel resource agents using `Send()` API — one agent per topic, fan-out/merge pattern
   - Conditional edges: error exit after curriculum RAG failure, re-sequencing loop from validator
5. **Created test data before any code** — `tests/sample_data.py` (2 students) and `rag/data/ptb_*.json` (PTB curriculum for RAG)
6. **Produced `docs/plan-v1.md`** — architecture reference spec (the "why" and "what")

### Key artifact
`docs/plan-v1.md` — complete architecture: state schema, all 6 agent specs, edge functions, API schema, RAG pipeline design.

---

## Phase 2 — Execution Checklist (Session 1, end)

**Goal:** Convert the architecture plan into an ordered build checklist.

### What we did

Converted `plan-v1.md` into `docs/follow-plan-v1.md` — a flat, 15-step ordered checklist where:
- Each step maps to **exactly one file**
- Each step has a **concrete verification command** (cell in `tests/walkthrough.ipynb`)
- Steps are ordered so nothing depends on something not yet built
- The notebook is the **single source of truth** for manual validation — not asserts, real outputs

### Why a separate checklist

`plan-v1.md` answers "what to build and why."  
`follow-plan-v1.md` answers "what to build next and how to know it works."

Keeping them separate prevents the architecture document from being cluttered with implementation details, and lets the checklist be updated as you learn (e.g., switching from SQLiteSaver to MemorySaver mid-build).

---

## Phase 3 — Incremental Execution (Sessions 2–4)

**Goal:** Build one step at a time, verify, then move on.

### The rule

> Do not proceed to Step N+1 until Step N is verified in the walkthrough notebook.

### What we built, in order

| Step | What | File |
|------|------|------|
| 1 | Project foundation, dependencies, folder skeleton | `requirements.txt`, `.env.example` |
| 2 | Shared graph state schema | `graph/state.py` |
| 3 | PTB curriculum RAG data | `rag/data/ptb_mathematics.json`, `rag/data/ptb_general_science.json` |
| 4 | Vector store + embedder | `rag/standards_embedder.py` |
| 5 | Curriculum alignment agent (RAG query) | `agents/curriculum_agent.py` |
| 6 | Diagnostic agent | `agents/diagnostic_agent.py` |
| 7 | Sequencing agent | `agents/sequencing_agent.py` |
| 8 | Resource agent (parallel, Tavily search) | `agents/resource_agent.py`, `tools/tavily_search.py` |
| 9 | Plan generation agent | `agents/plan_generation_agent.py` |
| 10 | Validator agent | `agents/validator_agent.py` |
| 11 | Graph edges (conditional routing) | `graph/edges.py` |
| 12 | Graph wiring | `graph/graph_builder.py` |
| 13 | FastAPI layer | `api/main.py`, `api/schemas.py` |
| 14 | Streamlit UI | `ui/app.py` |
| 15 | End-to-end verification | `tests/walkthrough.ipynb` |

### Key decisions made during execution

- **Switched MemorySaver over SqliteSaver** — `SqliteSaver` returns a context manager in this LangGraph version, MemorySaver is simpler and sufficient for single-session use
- **Added `USE_TAVILY=False` env flag** — mock URLs for local testing without burning Tavily quota
- **Config.py for per-agent model constants** — each agent imports its own constant, easy to swap models independently
- **`_pending_sample` pattern in Streamlit** — solved widget-key-after-instantiation error; process the pending flag before the widget renders on the next rerun
- **Stable UUID keys for Streamlit rows** — prevented wrong-row deletion bug when removing from a list

### How bugs were handled

Every bug followed the same process:
1. Reproduce consistently
2. Identify root cause (don't guess)
3. Fix exactly that — no workarounds, no defensive code

Examples: Streamlit mixed numeric types error → all default scores changed to `50.0` (float). FastAPI missing env vars at startup → `load_dotenv()` moved to the very top of `main.py` before any other imports.

---

## What Claude.md and AGENTS.md are for

| File | Purpose |
|------|---------|
| `AGENTS.md` | Business requirements + code guidelines. Every session starts by reading this. |
| `CLAUDE.md` | AI assistant behavior rules — how to approach tasks, what tools to use, coding standards. |

These files are checked into the repo so they apply to every session automatically, without needing to re-explain context.

---

## Key files to share

| File | What it contains |
|------|-----------------|
| `AGENTS.md` | Business requirements and constraints |
| `docs/plan-v1.md` | Architecture, tech decisions, design rationale |
| `docs/follow-plan-v1.md` | Step-by-step execution checklist |
| `tests/walkthrough.ipynb` | Live verification — real inputs, real outputs at each stage |

---

## What made this approach effective

1. **Architecture before code** — every design decision (RAG threshold, parallel agents, state schema) was locked in before implementation started. No mid-build rewrites.
2. **Separate "what" from "how to build it"** — plan-v1.md and follow-plan-v1.md serve different purposes.
3. **Verify every increment** — the notebook is the executable proof that each step works. Never skip verification.
4. **Update the plan when reality diverges** — when MemorySaver replaced SqliteSaver, the checklist was updated to reflect reality. The plan is a living document, not a contract.
5. **Scope discipline** — V1 vs V2 split was made explicit upfront. Student storage, check-in saving, Next.js frontend were deferred to V2. This kept V1 completable.
