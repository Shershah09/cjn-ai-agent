import re
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import tool
from app.db.database import AsyncSessionLocal
from app.db.models import B2BLead

class B2BLeadInput(BaseModel):
    org_type: Literal["employer", "college_tpo"] = Field(
        description="Use 'employer' for companies/recruiters, or 'college_tpo' for colleges/universities."
    )
    org_name: str = Field(min_length=2, description="Official name of the company or college.")
    contact_phone: str = Field(description="10-digit Indian mobile number (with or without +91).")
    roles_or_streams: str = Field(description="Job roles to hire or graduating student streams (e.g., B.Tech AI&DS, MBA).")
    estimated_headcount: int = Field(gt=0, description="Number of openings or students participating.")
    contact_person: Optional[str] = Field(default=None, description="Name of HR manager or TPO.")
    contact_email: Optional[str] = Field(default=None, description="Official work or college email.")

    @field_validator("contact_phone")
    @classmethod
    def validate_indian_phone(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if digits.startswith("91") and len(digits) == 12:
            digits = digits[2:]
        if len(digits) != 10 or digits[0] not in "6789":
            raise ValueError("Please provide a valid 10-digit Indian mobile number.")
        return f"+91-{digits}"

@tool(args_schema=B2BLeadInput)
async def save_b2b_lead(
    org_type: Literal["employer", "college_tpo"],
    org_name: str,
    contact_phone: str,
    roles_or_streams: str,
    estimated_headcount: int,
    contact_person: Optional[str] = None,
    contact_email: Optional[str] = None
) -> str:
    """Save a verified Employer hiring inquiry or College TPO campus drive request to the CJN database."""
    async with AsyncSessionLocal() as session:
        lead = B2BLead(
            org_type=org_type,
            org_name=org_name.strip(),
            contact_person=contact_person,
            contact_phone=contact_phone,
            contact_email=contact_email,
            target_roles_or_streams=roles_or_streams.strip(),
            estimated_headcount=estimated_headcount,
            status="new"
        )
        session.add(lead)
        await session.commit()
        await session.refresh(lead)

    return (
        f"✅ Lead saved (ID: {lead.id}). CJN's partnerships team will reach out to "
        f"{lead.org_name} on {lead.contact_phone} regarding {lead.estimated_headcount} positions/students."
    )