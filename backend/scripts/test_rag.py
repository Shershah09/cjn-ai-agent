import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.db.models import CJNKnowledgeDoc
from app.db.embeddings import get_text_embedding

async def search_test(question: str):
    q_vec = await get_text_embedding(question)
    async with AsyncSessionLocal() as session:
        similarity = (1 - CJNKnowledgeDoc.embedding.cosine_distance(q_vec)).label("similarity")
        stmt = (
            select(CJNKnowledgeDoc.category, similarity, CJNKnowledgeDoc.content)
            .where(CJNKnowledgeDoc.embedding.cosine_distance(q_vec) < 0.55)
            .order_by(similarity.desc())
            .limit(2)
        )
        rows = (await session.execute(stmt)).all()

    print(f"\n❓ Query: {question}")
    for cat, sim, content in rows:
        print(f"   ✅ [{cat}] (score={sim:.3f}): {content[:110]}...")

async def main():
    await search_test("I missed scanning the QR code on the live stream, how do I apply?")
    await search_test("Do you provide GST invoice if our company buys the ₹14,999 plan?")
    await search_test("How can our college organize a placement drive for final year students?")

if __name__ == "__main__":
    asyncio.run(main())