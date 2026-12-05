from typing import Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.db.models import LiveJob

class JobSearchInput(BaseModel):
    role_or_sector: Optional[str] = Field(
        default=None,
        description="Job title keyword or sector such as 'Python', 'Data Analyst', 'IT', 'BFSI', or 'Manufacturing'."
    )
    city: Optional[str] = Field(
        default=None,
        description="Target Indian city such as 'Pune', 'Mumbai', 'Bengaluru', or 'Nagpur'."
    )
    experience_level: Optional[str] = Field(
        default=None,
        description="Experience level such as 'Fresher' or '1-3 yrs'."
    )

@tool(args_schema=JobSearchInput)
async def search_live_jobs(
    role_or_sector: Optional[str] = None,
    city: Optional[str] = None,
    experience_level: Optional[str] = None
) -> str:
    """Search active live-broadcast job openings on CJN by role/sector, city, and experience level."""
    async with AsyncSessionLocal() as session:
        stmt = select(LiveJob).where(LiveJob.is_active == True)

        if role_or_sector:
            pattern = f"%{role_or_sector.strip()}%"
            stmt = stmt.where(
                (LiveJob.title.ilike(pattern)) | (LiveJob.sector.ilike(pattern))
            )
        if city:
            stmt = stmt.where(LiveJob.city.ilike(f"%{city.strip()}%"))
        if experience_level:
            stmt = stmt.where(LiveJob.experience_level.ilike(f"%{experience_level.strip()}%"))

        result = await session.execute(stmt.limit(5))
        jobs = result.scalars().all()

    if not jobs:
        return "No active live-broadcast jobs matched those exact filters right now."

    lines = []
    for idx, job in enumerate(jobs, start=1):
        lines.append(
            f"{idx}. {job.title} at {job.company_name} | Sector: {job.sector} | "
            f"City: {job.city} | Exp: {job.experience_level} | CTC: {job.salary_range_inr} | "
            f"Apply/QR Link: {job.qr_apply_url}"
        )
    return "\n".join(lines)
