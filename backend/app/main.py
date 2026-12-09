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


@app.post("/chat", response_model=ChatResponse, dependencies=[Depends(check_rate_limit)])
async def chat_endpoint(payload: ChatRequest):
    if workflow.agent_graph is None:
        raise HTTPException(status_code=503, detail="Agent workflow is still initializing.")

    async with _thread_locks[payload.thread_id]:
        config = {"configurable": {"thread_id": payload.thread_id}}
        input_state = {
            "messages": [("user", payload.message)],
        }
        if payload.initial_role_hint in {"candidate", "employer", "college_tpo"}:
            input_state["user_role"] = payload.initial_role_hint

        result = await workflow.agent_graph.ainvoke(input_state, config=config)

    messages = result.get("messages", [])
    ai_reply = ""
    for msg in reversed(messages):
        if getattr(msg, "type", None) == "ai" and msg.content:
            raw = msg.content
            if isinstance(raw, list):
                ai_reply = "\n".join(
                    b.get("text", "") for b in raw if isinstance(b, dict) and b.get("type") == "text"
                ).strip()
            else:
                ai_reply = str(raw).strip()
            if ai_reply:
                break

    detected = result.get("user_role") or result.get("detected_role") or "visitor"

    return ChatResponse(
        thread_id=payload.thread_id,
        detected_role=detected,
        reply=ai_reply or "I'm sorry, I couldn't generate a response right now. Please try again.",
    )


@app.get("/api/leads", dependencies=[Depends(verify_admin)])
async def list_leads(org_type: str | None = None):
    async with AsyncSessionLocal() as session:
        stmt = select(B2BLead).order_by(B2BLead.created_at.desc())
        if org_type:
            stmt = stmt.where(B2BLead.org_type == org_type)
        rows = (await session.execute(stmt)).scalars().all()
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
            for lead in rows
        ]


@app.patch("/api/leads/{lead_id}/status", dependencies=[Depends(verify_admin)])
async def update_lead_status(lead_id: UUID, body: LeadStatusUpdate):
    async with AsyncSessionLocal() as session:
        lead = await session.get(B2BLead, lead_id)
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")
        lead.status = body.status
        await session.commit()
        return {"id": str(lead.id), "status": lead.status}