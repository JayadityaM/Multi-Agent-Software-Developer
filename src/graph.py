import sqlite3
from typing import Annotated
from langgraph.graph import StateGraph, START, END
# Note: In newer langgraph, SqliteSaver is in langgraph.checkpoint.sqlite
from langgraph.checkpoint.sqlite import SqliteSaver

from src.state import AgentState
from src.agents.planner import run_planner
from src.agents.architect import run_architect
from src.agents.coder import run_coder
from src.tools.github_push import push_to_github

def human_review_plan(state: AgentState) -> AgentState:
    # This node acts as an interrupt boundary.
    return state

def human_review_architecture(state: AgentState) -> AgentState:
    # This node acts as an interrupt boundary.
    return state

def route_after_plan(state: AgentState) -> str:
    if state.get("status") == "rejected":
        return "planner"
    return "architect"

def route_after_architecture(state: AgentState) -> str:
    if state.get("status") == "rejected":
        return "architect"
    return "coder"

def build_graph(conn_string="checkpoints.sqlite"):
    builder = StateGraph(AgentState)

    builder.add_node("planner", run_planner)
    builder.add_node("human_review_plan", human_review_plan)
    builder.add_node("architect", run_architect)
    builder.add_node("human_review_architecture", human_review_architecture)
    builder.add_node("coder", run_coder)
    builder.add_node("github_push", push_to_github)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "human_review_plan")
    
    builder.add_conditional_edges(
        "human_review_plan",
        route_after_plan,
        {
            "planner": "planner",
            "architect": "architect",
        }
    )

    builder.add_edge("architect", "human_review_architecture")
    
    builder.add_conditional_edges(
        "human_review_architecture",
        route_after_architecture,
        {
            "architect": "architect",
            "coder": "coder"
        }
    )

    builder.add_edge("coder", "github_push")
    builder.add_edge("github_push", END)

    # Use SqliteSaver for checkpointing state
    conn = sqlite3.connect(conn_string, check_same_thread=False)
    memory = SqliteSaver(conn)
    
    graph = builder.compile(
        checkpointer=memory,
        interrupt_before=["human_review_plan", "human_review_architecture"]
    )
    
    return graph, conn
