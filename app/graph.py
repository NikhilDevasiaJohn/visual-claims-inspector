import asyncio
import logging

from langgraph.graph import StateGraph, START, END

from app.schemas.state import ClaimState
from app.agents.vision_agent import run_vision_agent
from app.agents.document_agent import run_document_agent
from app.agents.reconciliation_agent import run_reconciliation_agent
from app.agents.decision_agent import run_decision_agent

logger = logging.getLogger(__name__)


async def parallel_intake_node(state: ClaimState) -> dict:
    vision_patch, document_patch = await asyncio.gather(
        run_vision_agent(state),
        run_document_agent(state),
    )
    merged: dict = {**vision_patch, **document_patch}
    merged["tokens_used"] = {**vision_patch.get("tokens_used", {}), **document_patch.get("tokens_used", {})}
    merged["estimated_cost_usd"] = vision_patch.get("estimated_cost_usd", 0.0) + document_patch.get("estimated_cost_usd", 0.0)
    return merged


def build_graph() -> StateGraph:
    builder = StateGraph(ClaimState)
    builder.add_node("parallel_intake", parallel_intake_node)
    builder.add_node("reconciliation_agent", run_reconciliation_agent)
    builder.add_node("decision_agent", run_decision_agent)
    builder.add_edge(START, "parallel_intake")
    builder.add_edge("parallel_intake", "reconciliation_agent")
    builder.add_edge("reconciliation_agent", "decision_agent")
    builder.add_edge("decision_agent", END)
    return builder.compile()


graph = build_graph()