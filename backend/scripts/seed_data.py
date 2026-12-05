import asyncio
import sys
import os

# Allow importing 'app' when running from backend/
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import delete
from app.db.database import AsyncSessionLocal, init_db
from app.db.models import CJNKnowledgeDoc, LiveJob
from app.db.embeddings import get_batch_embeddings

CJN_KNOWLEDGE_CHUNKS = [
    {
        "category": "overview",
        "content": (
            "Continuous Job Network (CJN) is a 24x7 live video job broadcast and campus placement platform. "
            "Instead of static text job boards, employers showcase AI-powered video Job Descriptions (Video JDs) "
            "on continuous live streams, and candidates scan on-screen QR codes to apply instantly."
        ),
        "metadata": {"audience": "all", "topic": "platform_overview"}
    },
    {
        "category": "candidate_rules",
        "content": (
            "How candidates apply on CJN: Watch the live sector stream on web or mobile, scan the QR code displayed "
            "during a matching job slot, and submit a 45-to-60-second AI video resume alongside basic profile details. "
            "Job browsing and QR applications are completely free for candidates."
        ),
        "metadata": {"audience": "candidate", "topic": "application_process"}
    },
    {
        "category": "sectors",
        "content": (
            "CJN broadcasts jobs across 10 core industry sectors: Information Technology (IT & Software), "
            "BFSI (Banking, Financial Services & Insurance), Manufacturing & Engineering, Healthcare & Pharma, "
            "Retail & E-Commerce, Logistics & Supply Chain, EdTech & Education, Hospitality, Real Estate, and BPO/KPO."
        ),
        "metadata": {"audience": "all", "topic": "industry_sectors"}
    },
    {
        "category": "employer_pricing",
        "content": (
            "CJN Employer & Recruiter Packages (INR): "
            "1. Starter Slot (₹4,999): 1 AI Video JD creation + 7 days of scheduled live broadcast rotation + direct QR applicant dashboard. "
            "2. Growth Hiring Pack (₹14,999): 5 AI Video JDs + 30 days prime-time broadcast rotation + priority candidate shortlisting. "
            "3. Enterprise / Bulk Drive (Custom pricing starting ₹35,000): Unlimited Video JDs, dedicated live hiring marathon slot, and account manager."
        ),
        "metadata": {"audience": "employer", "topic": "pricing_plans"}
    },
    {
        "category": "campus_tpo",
        "content": (
            "CJN Campus Placement Drives for Colleges & TPOs: Training & Placement Officers can register their institution "
            "to host virtual multi-company placement drives, broadcast graduating batch profiles to partner recruiters, "
            "and access AI mock-interview readiness tools for final-year students."
        ),
        "metadata": {"audience": "college_tpo", "topic": "campus_drives"}
    },
    {
        "category": "broadcast_schedule",
        "content": (
            "CJN Live Broadcast Schedule: Streams run 24x7. Peak live recruiter Q&A and flash hiring windows run "
            "Monday to Saturday from 10:00 AM to 1:00 PM IST (IT, BFSI & Corporate roles) and 4:00 PM to 7:00 PM IST "
            "(Core Engineering, Manufacturing, Sales & Fresher drives)."
        ),
        "metadata": {"audience": "all", "topic": "timings"}
    },
    {
        "category": "broadcast_schedule",
        "content": (
            "CJN Live Broadcast Schedule: Streams run 24x7. Peak live recruiter Q&A and flash hiring windows run "
            "Monday to Saturday from 10:00 AM to 1:00 PM IST (IT, BFSI & Corporate roles) and 4:00 PM to 7:00 PM IST "
            "(Core Engineering, Manufacturing, Sales & Fresher drives)."
        ),
        "metadata": {"audience": "all", "topic": "timings"}
    },  # <-- MAKE SURE THIS COMMA IS HERE
    {
        "category": "video_resume_guide",
        "content": (
            "CJN 60-Second AI Video Resume Guidelines for Candidates: Record in a well-lit quiet room in portrait or landscape mode. "
            "Structure your pitch in 3 parts: (1) 10s Introduction & Degree/Current Role, (2) 30s Core Technical Skills & Best Project, "
            "(3) 15s Why you fit the role and city preference. Keep file size under 50 MB."
        ),
        "metadata": {"audience": "candidate", "topic": "video_resume"}
    },
    {
        "category": "billing_and_gst",
        "content": (
            "CJN Payment & GST Policy: All employer and campus drive packages are billed in INR (₹) via Razorpay "
            "(UPI, NetBanking, Corporate Cards). 18% GST is applicable on all plans, and a GST-compliant tax invoice "
            "is generated immediately after payment."
        ),
        "metadata": {"audience": "employer", "topic": "billing"}
    },
    {
        "category": "qr_troubleshooting",
        "content": (
            "QR Code Application Troubleshooting: If a live broadcast job slot switches before you finish scanning, "
            "open the 'Recent Broadcasts' tab on CJN or ask the CJN AI Assistant for the role's direct apply link. "
            "Each job's QR link remains active for 72 hours after its live broadcast window."
        ),
        "metadata": {"audience": "candidate", "topic": "qr_help"}
    },
    {
        "category": "campus_drive_process",
        "content": (
            "How College TPO Campus Drives Work on CJN: Step 1 - TPO submits college accreditation, graduating batch size, "
            "and branch list. Step 2 - CJN schedules a dedicated 2-hour live campus showcase stream. Step 3 - Partner recruiters "
            "shortlist students directly from AI video resumes and conduct virtual interviews."
        ),
        "metadata": {"audience": "college_tpo", "topic": "tpo_workflow"}
    }
  
]

SAMPLE_LIVE_JOBS = [
    LiveJob(
        title="Junior Python & FastAPI Developer",
        company_name="TechNova Solutions",
        sector="IT",
        city="Pune",
        experience_level="Fresher",
        salary_range_inr="₹4.2 LPA - ₹5.5 LPA",
        qr_apply_url="https://cjn.in/apply/tn-py-01",
        is_active=True
    ),
    LiveJob(
        title="Associate Data Analyst",
        company_name="FinEdge Analytics",
        sector="BFSI",
        city="Mumbai",
        experience_level="Fresher",
        salary_range_inr="₹5.0 LPA - ₹6.5 LPA",
        qr_apply_url="https://cjn.in/apply/fe-da-02",
        is_active=True
    ),
    LiveJob(
        title="Graduate Engineer Trainee (Mechanical)",
        company_name="Bharat Precision Auto",
        sector="Manufacturing",
        city="Pune",
        experience_level="Fresher",
        salary_range_inr="₹3.6 LPA - ₹4.4 LPA",
        qr_apply_url="https://cjn.in/apply/bp-get-03",
        is_active=True
    ),
    LiveJob(
        title="Full Stack React + Node Developer",
        company_name="CloudPulse Systems",
        sector="IT",
        city="Bengaluru",
        experience_level="1-3 yrs",
        salary_range_inr="₹7.5 LPA - ₹10.0 LPA",
        qr_apply_url="https://cjn.in/apply/cp-fs-04",
        is_active=True
    ),
    LiveJob(
        title="Relationship Officer - Retail Banking",
        company_name="Horizon FinCorp",
        sector="BFSI",
        city="Nagpur",
        experience_level="Fresher",
        salary_range_inr="₹3.2 LPA - ₹4.0 LPA",
        qr_apply_url="https://cjn.in/apply/hf-ro-05",
        is_active=True
    ),
]

async def seed():
    print("Initializing database tables...")
    await init_db()

    texts = [item["content"] for item in CJN_KNOWLEDGE_CHUNKS]
    print(f"Generating 768-dim Gemini embeddings for {len(texts)} CJN knowledge chunks...")
    vectors = await get_batch_embeddings(texts)

    async with AsyncSessionLocal() as session:
        await session.execute(delete(CJNKnowledgeDoc))
        await session.execute(delete(LiveJob))

        for item, vector in zip(CJN_KNOWLEDGE_CHUNKS, vectors):
            doc = CJNKnowledgeDoc(
                category=item["category"],
                content=item["content"],
                doc_metadata=item["metadata"],
                embedding=vector
            )
            session.add(doc)

        for job in SAMPLE_LIVE_JOBS:
            session.add(job)

        await session.commit()
    print("✅ Seeded 6 vector knowledge chunks and 5 live jobs into PostgreSQL!")

if __name__ == "__main__":
    asyncio.run(seed())

