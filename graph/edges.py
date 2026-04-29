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
