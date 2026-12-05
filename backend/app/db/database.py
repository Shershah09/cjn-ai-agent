from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
from app.config import settings


def _build_async_db_config(raw_url: str) -> tuple[str, dict]:
    """Convert standard postgres:// or Neon sslmode URLs for SQLAlchemy + asyncpg."""
    if raw_url.startswith("postgres://"):
        url = raw_url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif raw_url.startswith("postgresql://") and "+asyncpg" not in raw_url:
        url = raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    else:
        url = raw_url

    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    connect_args = {}

    # Strip libpq-only SSL params that asyncpg rejects and enable SSL via connect_args
    if "sslmode" in query or "neon.tech" in parsed.netloc:
        query.pop("sslmode", None)
        query.pop("channel_binding", None)
        connect_args["ssl"] = True

    clean_query = urlencode(query, doseq=True)
    clean_url = urlunparse(parsed._replace(query=clean_query))
    return clean_url, connect_args


ASYNC_DB_URL, CONNECT_ARGS = _build_async_db_config(settings.DATABASE_URL)

engine = create_async_engine(
    ASYNC_DB_URL,
    echo=False,
    connect_args=CONNECT_ARGS,
    pool_pre_ping=True,
)
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


async def init_db():
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        await conn.run_sync(Base.metadata.create_all)