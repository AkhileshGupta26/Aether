from typing import Annotated, Dict, List, TypedDict, Union
from langgraph.graph import StateGraph, END
import asyncio

from agents.architect import run_architect, run_iterative_architect
from agents.planner import run_planner
from agents.developer import run_developer
from agents.refiner import run_refiner
from agents.reviewer import run_reviewer
from agents.debugger import run_debugger
from sandbox.e2b_manager import AetherSandbox

class AgentState(TypedDict):
    project_id: str
    prompt: str
    spec: Dict
    plan: Dict
    files: Dict[str, str]
    logs: List[Dict]
    status: str
    build_success: bool
    debug_iterations: int
    max_debug_iterations: int
    preview_url: Optional[str]

async def architect_node(state: AgentState):
    # Logic for architect
    pass

async def planner_node(state: AgentState):
    # Logic for planner
    pass

async def developer_node(state: AgentState):
    # Logic for developer
    pass

async def reviewer_node(state: AgentState):
    # Logic for reviewer
    pass

async def sandbox_node(state: AgentState):
    # Logic for sandbox installation and build
    pass

async def debugger_node(state: AgentState):
    # Logic for debugging
    pass

def should_debug(state: AgentState):
    if state["build_success"]:
        return END
    if state["debug_iterations"] >= state["max_debug_iterations"]:
        return END
    return "debugger"

# Construct Graph
workflow = StateGraph(AgentState)

workflow.add_node("architect", architect_node)
workflow.add_node("planner", planner_node)
workflow.add_node("developer", developer_node)
workflow.add_node("reviewer", reviewer_node)
workflow.add_node("sandbox", sandbox_node)
workflow.add_node("debugger", debugger_node)

workflow.set_entry_point("architect")
workflow.add_edge("architect", "planner")
workflow.add_edge("planner", "developer")
workflow.add_edge("developer", "reviewer")
workflow.add_edge("reviewer", "sandbox")

workflow.add_conditional_edges(
    "sandbox",
    should_debug,
    {
        "debugger": "debugger",
        END: END
    }
)

workflow.add_edge("debugger", "sandbox")

app = workflow.compile()
