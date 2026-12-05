import asyncio
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.db.database import AsyncSessionLocal, init_db
from app.db.models import B2BLead
from app.graph import workflow

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "cjn-admin-2026")

_thread_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

# Rate limiting: max 15 chat requests per 60 seconds per IP
RATE_LIMIT_WINDOW = 60
RATE_LIMIT_MAX = 15
_ip_requests: dict[str, list[float]] = defaultdict(list)


def check_rate_limit(request: Request):
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    _ip_requests[ip] = [t for t in _ip_requests[ip] if now - t < RATE_LIMIT_WINDOW]
    if len(_ip_requests[ip]) >= RATE_LIMIT_MAX:
        raise HTTPException(status_code=429, detail="Too many requests. Please wait a minute.")
    _ip_requests[ip].append(now)


def verify_admin(x_admin_key: str = Header(...)):
    if x_admin_key != ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid Admin API Key")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await workflow.init_agent_graph()
    yield
    await workflow.close_agent_graph()


app = FastAPI(title="CJN Multi-Agent AI API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    
    ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "*").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


class ChatRequest(BaseModel):
    thread_id: str = Field(..., description="Unique session ID per user/browser")
    message: str = Field(..., description="User message text")
    initial_role_hint: Optional[str] = Field(
        default=None,
        description="Optional frontend role pill selection: candidate | employer | college_tpo",
    )


class ChatResponse(BaseModel):
    thread_id: str
    detected_role: str
    reply: str


class LeadStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(new|contacted|scheduled)$")


@app.get("/")
async def serve_widget():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/admin")
async def serve_admin():
    return FileResponse(FRONTEND_DIR / "admin.html")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "cjn-ai-agent"}


@app.get("/api/leads", dependencies=[Depends(verify_admin)])
async def list_b2b_leads(org_type: Optional[str] = None):
    async with AsyncSessionLocal() as session:
        stmt = select(B2BLead).order_by(B2BLead.created_at.desc())
        if org_type:
            stmt = stmt.where(B2BLead.org_type == org_type)
        result = await session.execute(stmt)
        leads = result.scalars().all()
        return [
            {
                "id": str(lead.id),
                "org_type": lead.org_type,
                "org_name": lead.org_name,
                "contact_person": lead.contact_person,
                "contact_phone": lead.contact_phone,
                "contact_email": lead.contact_email,
                "target_roles_or_streams": lead.target_roles_or_streams,
                "estimated_headcount": lead.estimated_headcount,
                "status": lead.status,
                "created_at": lead.created_at.isoformat() if lead.created_at else None,
            }
            for lead in leads
        ]


@app.patch("/api/leads/{lead_id}/status", dependencies=[Depends(verify_admin)])
async def update_lead_status(lead_id: UUID, payload: LeadStatusUpdate):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(B2BLead).where(B2BLead.id == lead_id))
        lead = result.scalar_one_or_none()
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")
        lead.status = payload.status
        await session.commit()
        return {"id": str(lead.id), "status": lead.status}


@app.post("/chat", response_model=ChatResponse, dependencies=[Depends(check_rate_limit)])
async def chat_endpoint(req: ChatRequest):
    lock = _thread_locks[req.thread_id]
    async with lock:
        config = {"configurable": {"thread_id": req.thread_id}}
        input_state = {"messages": [("user", req.message)]}
        if req.initial_role_hint:
            input_state["user_role"] = req.initial_role_hint

        result = await workflow.cjn_agent.ainvoke(input_state, config=config)
        raw_content = result["messages"][-1].content

        if isinstance(raw_content, list):
            final_msg = "\n".join(
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in raw_content
                if not isinstance(block, dict) or block.get("type") == "text"
            ).strip()
        else:
            final_msg = str(raw_content)

        return ChatResponse(
            thread_id=req.thread_id,
            detected_role=result.get("user_role", "visitor"),
            reply=final_msg,
        )