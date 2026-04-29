from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from agents.curriculum_agent import curriculum_node
from agents.diagnostic_agent import diagnostic_node
from agents.plan_generation_agent import plan_generation_node
from agents.resource_agent import resource_agent_node
from agents.sequencing_agent import sequencing_node
from agents.validator_agent import validator_node
from graph.edges import check_curriculum_error, fan_out_to_resource_agents, should_resequence
from graph.state import TutoringState


def build_graph():
    """Build and compile the tutoring pipeline graph."""
    builder = StateGraph(TutoringState)

    builder.add_node("diagnostic_node", diagnostic_node)
    builder.add_node("curriculum_node", curriculum_node)
    builder.add_node("sequencing_node", sequencing_node)
    builder.add_node("resource_agent_node", resource_agent_node)
    builder.add_node("plan_generation_node", plan_generation_node)
    builder.add_node("validator_node", validator_node)

    builder.add_edge(START, "diagnostic_node")
    builder.add_edge("diagnostic_node", "curriculum_node")

    builder.add_conditional_edges(
        "curriculum_node",
        check_curriculum_error,
        {"end": END, "continue": "sequencing_node"},
    )

    builder.add_conditional_edges(
        "sequencing_node",
        fan_out_to_resource_agents,
    )

    builder.add_edge("resource_agent_node", "plan_generation_node")
    builder.add_edge("plan_generation_node", "validator_node")

    builder.add_conditional_edges(
        "validator_node",
        should_resequence,
        {"end": END, "resequence": "sequencing_node"},
    )

    return builder.compile(checkpointer=MemorySaver())
