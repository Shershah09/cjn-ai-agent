import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.tools.rag_tool import retrieve_cjn_faq
from app.tools.jobs_tool import search_live_jobs
from app.tools.leads_tool import save_b2b_lead

async def run_tests():
    print("--- 1. Testing Vector RAG Tool ---")
    rag_res = await retrieve_cjn_faq.ainvoke({"query": "How much does it cost for a company to post video JDs?"})
    print(rag_res, "\n")

    print("--- 2. Testing Live Jobs Search Tool ---")
    jobs_res = await search_live_jobs.ainvoke({"city": "Pune", "experience_level": "Fresher"})
    print(jobs_res, "\n")

    print("--- 3. Testing B2B Lead Capture Tool ---")
    lead_res = await save_b2b_lead.ainvoke({
        "org_type": "college_tpo",
        "org_name": "Pune Institute of Computer Technology",
        "contact_phone": "9876543210",
        "roles_or_streams": "B.E. AI & Data Science, Computer Engineering",
        "estimated_headcount": 120,
        "contact_person": "Prof. Sharma"
    })
    print(lead_res)

if __name__ == "__main__":
    asyncio.run(run_tests())