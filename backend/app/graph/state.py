from typing import Annotated, Literal, Optional
from typing_extensions import TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

UserPersona = Literal["candidate", "employer", "college_tpo", "visitor", "unknown"]

class CandidateContext(TypedDict, total=False):
    target_role: Optional[str]
    city: Optional[str]
    experience_level: Optional[str]
    wants_video_script: bool

class B2BContext(TypedDict, total=False):
    org_name: Optional[str]
    contact_phone: Optional[str]
    contact_email: Optional[str]
    roles_or_streams: Optional[str]
    estimated_headcount: Optional[int]
    lead_saved: bool

class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    user_role: UserPersona
    candidate_profile: CandidateContext
    b2b_profile: B2BContext
    loop_count: int