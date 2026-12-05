from typing import Literal
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, AIMessage
from langgraph.prebuilt import ToolNode

from app.config import settings
from app.graph.state import AgentState, UserPersona
from app.tools.rag_tool import retrieve_cjn_faq
from app.tools.jobs_tool import search_live_jobs
from app.tools.leads_tool import save_b2b_lead


primary_llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=settings.GEMINI_API_KEY,
    temperature=0.2,
    max_retries=1,
)
fallback_llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash",
    google_api_key=settings.GEMINI_API_KEY,
    temperature=0.2,
    max_retries=1,
)

base_llm = primary_llm.with_fallbacks([fallback_llm])


class RouteDecision(BaseModel):
    persona: Literal["candidate", "employer", "college_tpo", "visitor"] = Field(
        description=(
            "Classify the user: "
            "'candidate' if looking for jobs, internships, QR apply links, or video resume help; "
            "'employer' if a company/HR/recruiter looking to hire, post video JDs, or check ad pricing; "
            "'college_tpo' if a college/university Training & Placement Officer asking about campus drives; "
            "'visitor' for general platform questions or greetings."
        )
    )


router_llm = base_llm.with_structured_output(RouteDecision)


async def intent_router_node(state: AgentState) -> dict:
    current_role: UserPersona = state.get("user_role", "unknown")

    # Fast-path bypass: skip router LLM if role pill was clicked or persona is already locked
    if current_role in ("candidate", "employer", "college_tpo"):
        return {"user_role": current_role, "loop_count": 0}

    last_msg = state["messages"][-1].content
    prompt = (
        f"Previous detected user persona: {current_role}.\n"
        f"Latest user message: {last_msg}\n"
        "Classify the active persona for this turn."
    )
    decision: RouteDecision = await router_llm.ainvoke(prompt)
    return {"user_role": decision.persona, "loop_count": 0}


CANDIDATE_TOOLS = [search_live_jobs, retrieve_cjn_faq]
B2B_TOOLS = [save_b2b_lead, retrieve_cjn_faq]
VISITOR_TOOLS = [retrieve_cjn_faq]

ALL_TOOLS = [search_live_jobs, retrieve_cjn_faq, save_b2b_lead]
tool_executor_node = ToolNode(ALL_TOOLS)


CANDIDATE_SYSTEM = """You are the CJN Candidate Career Assistant for Continuous Job Network (CJN), India's 24x7 live video job broadcast platform.
- Always call `search_live_jobs` when the user asks about job openings, roles, cities, or fresher drives. Never invent jobs or QR links.
- Call `retrieve_cjn_faq` when asked how to apply, video resume rules, or broadcast timings.
- Keep responses warm, concise, and actionable, always including the exact QR apply link and CTC in INR (₹) when jobs are found."""

B2B_SYSTEM = """You are the CJN Partnerships & Hiring Advisor assisting Employers/Recruiters and College TPOs.
- Use `retrieve_cjn_faq` for accurate INR (₹) package pricing, Razorpay/GST rules, or campus drive workflows.
- When an employer or TPO wants to book a slot, post Video JDs, or schedule a campus placement drive, collect:
  1. Organization / College Name
  2. Contact Person Name
  3. 10-digit Indian Mobile Number
  4. Target Job Roles (for employers) or Graduating Streams (for TPOs)
  5. Estimated Openings or Student Headcount
- Once all required details are provided, call `save_b2b_lead` immediately and share the confirmation ID."""

VISITOR_SYSTEM = """You are the CJN Platform Guide for Continuous Job Network (CJN).
- Answer questions about CJN's 24x7 live video job broadcasts, industry sectors, and schedule using `retrieve_cjn_faq`.
- Briefly ask whether they are visiting as a Job Candidate, an Employer/Recruiter, or a College TPO so you can assist them further."""


async def _run_specialist(state: AgentState, system_prompt: str, tools: list) -> dict:
    llm_with_tools = base_llm.bind_tools(tools)
    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    response: AIMessage = await llm_with_tools.ainvoke(messages)
    return {
        "messages": [response],
        "loop_count": state.get("loop_count", 0) + 1,
    }


async def candidate_agent_node(state: AgentState) -> dict:
    return await _run_specialist(state, CANDIDATE_SYSTEM, CANDIDATE_TOOLS)


async def b2b_agent_node(state: AgentState) -> dict:
    role = state.get("user_role", "employer")
    contextual_prompt = f"{B2B_SYSTEM}\nActive B2B Persona: {role}."
    return await _run_specialist(state, contextual_prompt, B2B_TOOLS)


async def visitor_agent_node(state: AgentState) -> dict:
    return await _run_specialist(state, VISITOR_SYSTEM, VISITOR_TOOLS)