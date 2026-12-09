from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool

from app.config import settings
from app.graph.state import AgentState
from app.graph.nodes import (
    intent_router_node,
    candidate_agent_node,
    b2b_agent_node,
    visitor_agent_node,
    tool_executor_node,
)


def route_by_persona(state: AgentState) -> str:
    role = state.get("user_role", "visitor")
    if role == "candidate":
        return "candidate_agent"
    if role in ("employer", "college_tpo"):
        return "b2b_agent"
    return "visitor_agent"


def should_continue_tools(state: AgentState) -> str:
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None) and state.get("loop_count", 0) < 4:
        return "tools"
    return END


def build_workflow() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("intent_router", intent_router_node)
    graph.add_node("candidate_agent", candidate_agent_node)
    graph.add_node("b2b_agent", b2b_agent_node)
    graph.add_node("visitor_agent", visitor_agent_node)
    graph.add_node("tools", tool_executor_node)

    graph.add_edge(START, "intent_router")

    graph.add_conditional_edges(
        "intent_router",
        route_by_persona,
        {
            "candidate_agent": "candidate_agent",
            "b2b_agent": "b2b_agent",
            "visitor_agent": "visitor_agent",
        },
    )

    for agent_node in ("candidate_agent", "b2b_agent", "visitor_agent"):
        graph.add_conditional_edges(
            agent_node,
            should_continue_tools,
            {"tools": "tools", END: END},
        )

    # Return tool results back to the active persona specialist
    graph.add_conditional_edges(
        "tools",
        route_by_persona,
        {
            "candidate_agent": "candidate_agent",
            "b2b_agent": "b2b_agent",
            "visitor_agent": "visitor_agent",
        },
    )

    return graph


# Global pool and compiled graph initialized at FastAPI startup
pg_pool: AsyncConnectionPool | None = None
cjn_agent = None
agent_graph = None


async def init_agent_graph():
    global pg_pool, cjn_agent, agent_graph
    pg_pool = AsyncConnectionPool(
        conninfo=settings.SYNC_DATABASE_URL,
        min_size=1,
        max_size=10,
        max_idle=120,
        max_lifetime=240,
        check=AsyncConnectionPool.check_connection,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 5,
        },
        open=False,
    )
    await pg_pool.open()
    checkpointer = AsyncPostgresSaver(pg_pool)
    await checkpointer.setup()
    cjn_agent = build_workflow().compile(checkpointer=checkpointer)
    agent_graph = cjn_agent
    return agent_graph


async def close_agent_graph():
    if pg_pool is not None:
        await pg_pool.close()