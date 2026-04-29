import uuid

import requests
import streamlit as st

API_URL = "http://localhost:8000/analyze"

SUBJECTS_ALL = ["Mathematics", "General Science", "English", "Urdu"]
SUBJECTS_SENIOR = ["Physics", "Chemistry", "Biology", "Computer Science"]


def _show_results(data: dict):
    gaps = data.get("diagnosed_gaps", [])
    with st.expander(f"Diagnosed Gaps ({len(gaps)} topics)", expanded=True):
        for g in gaps:
            severity = g.get("severity", "").upper()
            st.markdown(f"- **{g['topic']}** — {severity} ({g['score']:.0f}%)")

    trace = data.get("reasoning_trace", [])
    with st.expander(f"Reasoning Trace ({len(trace)} entries)"):
        for entry in trace:
            st.markdown(f"- {entry}")

    weeks = data.get("study_plan", {}).get("weeks", [])
    for week in weeks:
        with st.expander(f"Week {week['week']} — {week['theme']}", expanded=week["week"] == 1):
            st.markdown("**Learning Objectives**")
            for obj in week.get("learning_objectives", []):
                st.markdown(f"- {obj}")

            st.markdown("**Daily Tasks**")
            rows = [
                {
                    "Day": t["day"],
                    "Task": t["task"],
                    "Resource": t["resource_url"],
                    "Duration": f"{t.get('duration_minutes', 45)} min",
                }
                for t in week.get("daily_tasks", [])
            ]
            st.table(rows)

            st.markdown("**Check-in Questions**")
            for i, q in enumerate(week.get("check_in_questions", []), 1):
                st.markdown(f"{i}. {q}")

    score = data.get("validation_score")
    issues = data.get("validation_issues", [])
    suggestions = data.get("validation_suggestions", [])
    is_valid = score is not None and score == 1.0 and not issues

    label = f"Plan Validation — {'Passed' if is_valid else 'Issues Found'} ({score:.0%})" if score is not None else "Plan Validation"
    with st.expander(label):
        if issues:
            st.markdown("**Issues**")
            for issue in issues:
                st.warning(issue)
        if suggestions:
            st.markdown("**Suggestions**")
            for s in suggestions:
                st.info(s)
        if not issues and not suggestions:
            st.success("No issues found.")


# ── Page setup ────────────────────────────────────────────────────────────────

st.set_page_config(page_title="AI Tutoring System", layout="centered")
st.title("AI Tutoring System — Punjab Text Board")
st.caption("Generate a personalized 4-week study plan based on test results.")

# ── Inputs ────────────────────────────────────────────────────────────────────

col1, col2 = st.columns(2)
with col1:
    ptb_class = st.selectbox("Class", list(range(6, 13)))
with col2:
    subjects = SUBJECTS_ALL + (SUBJECTS_SENIOR if ptb_class >= 9 else [])
    subject = st.selectbox("Subject", subjects)

st.divider()
st.subheader("Test Results")

if "topics" not in st.session_state:
    st.session_state.topics = [{"id": str(uuid.uuid4()), "topic": "", "score": 50}]

to_remove = None
for i, row in enumerate(st.session_state.topics):
    rid = row["id"]
    c1, c2, c3 = st.columns([3, 2, 1])
    with c1:
        st.text_input(
            "Topic", key=f"topic_{rid}",
            label_visibility="collapsed", placeholder=f"Topic {i + 1}",
        )
    with c2:
        st.number_input(
            "Score", min_value=0.0, max_value=100.0,
            step=1.0, key=f"score_{rid}", label_visibility="collapsed",
        )
    with c3:
        if st.button("✕", key=f"remove_{rid}") and len(st.session_state.topics) > 1:
            to_remove = rid

if to_remove:
    st.session_state.topics = [r for r in st.session_state.topics if r["id"] != to_remove]
    st.rerun()

if st.button("+ Add Topic"):
    st.session_state.topics.append({"id": str(uuid.uuid4()), "topic": "", "score": 50})
    st.rerun()

# ── Generate ──────────────────────────────────────────────────────────────────

st.divider()
if st.button("Generate 4-Week Study Plan", type="primary", use_container_width=True):
    test_results = [
        {
            "topic": st.session_state.get(f"topic_{r['id']}", ""),
            "score": st.session_state.get(f"score_{r['id']}", 0),
            "max_score": 100,
        }
        for r in st.session_state.topics
        if st.session_state.get(f"topic_{r['id']}", "").strip()
    ]

    if not test_results:
        st.warning("Enter at least one topic before generating.")
    else:
        with st.spinner("Generating plan... this may take up to 60 seconds."):
            try:
                resp = requests.post(API_URL, json={
                    "ptb_class": ptb_class,
                    "subject": subject.lower().replace(" ", "_"),
                    "test_results": test_results,
                }, timeout=120)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                st.error(f"Could not reach the API: {e}")
                st.stop()

        if data["status"] == "error":
            st.warning(data.get("error_message", "Unknown error from pipeline."))
        else:
            _show_results(data)
