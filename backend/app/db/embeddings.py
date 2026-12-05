import math
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.config import settings

# Separate instances tuned for asymmetric document storage vs. user query retrieval
_doc_embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    google_api_key=settings.GEMINI_API_KEY,
    output_dimensionality=768,
    task_type="RETRIEVAL_DOCUMENT",
)

_query_embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    google_api_key=settings.GEMINI_API_KEY,
    output_dimensionality=768,
    task_type="RETRIEVAL_QUERY",
)

def _l2_normalize(vec: list[float]) -> list[float]:
    """Normalizes truncated 768-dim vectors to unit length for accurate cosine similarity."""
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec] if norm > 0 else vec

async def get_text_embedding(text: str) -> list[float]:
    """Converts a user search query into a normalized 768-float vector."""
    raw = await _query_embeddings.aembed_query(text)
    return _l2_normalize(raw)

async def get_batch_embeddings(texts: list[str]) -> list[list[float]]:
    """Batch-embeds document chunks and normalizes each vector."""
    raw_batch = await _doc_embeddings.aembed_documents(texts)
    return [_l2_normalize(vec) for vec in raw_batch]