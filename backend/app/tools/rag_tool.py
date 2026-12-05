from pydantic import BaseModel, Field
from langchain_core.tools import tool
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.db.models import CJNKnowledgeDoc
from app.db.embeddings import get_text_embedding

class KnowledgeQueryInput(BaseModel):
    query: str = Field(description="The user's question about CJN, broadcast timings, sectors, video resumes, or pricing.")

@tool(args_schema=KnowledgeQueryInput)
async def retrieve_cjn_faq(query: str) -> str:
    """Search Continuous Job Network (CJN) official policies, broadcast schedules, sectors, video resume rules, and pricing plans."""
    query_vector = await get_text_embedding(query)

    async with AsyncSessionLocal() as session:
        similarity = (1 - CJNKnowledgeDoc.embedding.cosine_distance(query_vector)).label("similarity")
        stmt = (
            select(
                CJNKnowledgeDoc.category,
                CJNKnowledgeDoc.content,
                similarity,
            )
            .where(CJNKnowledgeDoc.embedding.cosine_distance(query_vector) < 0.60)
            .order_by(similarity.desc())
            .limit(3)
        )
        result = await session.execute(stmt)
        rows = result.all()

    if not rows:
        return "No relevant CJN policy documents found."

    formatted = []
    for category, content, score in rows:
        formatted.append(f"[{category.upper()}] (relevance={score:.2f}): {content}")

    return "\n\n".join(formatted)