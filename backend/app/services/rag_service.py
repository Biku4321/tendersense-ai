import logging
import re
from typing import Optional
import google.generativeai as genai
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings

logger = logging.getLogger(__name__)
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
EMBEDDING_MODEL = "models/text-embedding-004"
EMBEDDING_DIM = 768


def _chunk_text(text_content: str) -> list[dict]:
    text_content = re.sub(r"\n{3,}", "\n\n", text_content.strip())
    paragraphs = re.split(r"\n\n+", text_content)
    chunks = []
    current = ""
    chunk_idx = 0
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current) + len(para) > CHUNK_SIZE and current:
            chunks.append({"index": chunk_idx, "text": current.strip()})
            overlap_text = current[-CHUNK_OVERLAP:] if len(current) > CHUNK_OVERLAP else current
            current = overlap_text + "\n\n" + para
            chunk_idx += 1
        else:
            current = current + "\n\n" + para if current else para
    if current.strip():
        chunks.append({"index": chunk_idx, "text": current.strip()})
    return chunks


def _get_embedding(text_content: str) -> list[float]:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY not set.")
    genai.configure(api_key=settings.gemini_api_key)
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=text_content,
        task_type="retrieval_document",
    )
    return result["embedding"]


def _get_query_embedding(query: str) -> list[float]:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY not set.")
    genai.configure(api_key=settings.gemini_api_key)
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=query,
        task_type="retrieval_query",
    )
    return result["embedding"]


async def ensure_pgvector(db: AsyncSession):
    await db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    await db.execute(text(f"""
        CREATE TABLE IF NOT EXISTS tender_chunks (
            id SERIAL PRIMARY KEY,
            tender_id VARCHAR(255) NOT NULL,
            chunk_index INTEGER NOT NULL,
            chunk_text TEXT NOT NULL,
            embedding vector({EMBEDDING_DIM}),
            created_at TIMESTAMPTZ DEFAULT NOW()
        )
    """))
    await db.execute(text("""
        CREATE INDEX IF NOT EXISTS idx_tender_chunks_tender_id
        ON tender_chunks (tender_id)
    """))
    await db.execute(text("""
        CREATE INDEX IF NOT EXISTS idx_tender_chunks_embedding
        ON tender_chunks USING hnsw (embedding vector_cosine_ops)
    """))
    await db.commit()


async def index_tender(db: AsyncSession, tender_id: str, raw_text: str):
    await db.execute(
        text("DELETE FROM tender_chunks WHERE tender_id = :tid"),
        {"tid": tender_id}
    )
    chunks = _chunk_text(raw_text)
    for chunk in chunks:
        embedding = _get_embedding(chunk["text"])
        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
        await db.execute(
            text("""
                INSERT INTO tender_chunks (tender_id, chunk_index, chunk_text, embedding)
                VALUES (:tid, :idx, :txt, :emb::vector)
            """),
            {"tid": tender_id, "idx": chunk["index"], "txt": chunk["text"], "emb": embedding_str}
        )
    await db.commit()
    logger.info(f"Indexed {len(chunks)} chunks for tender {tender_id}")


async def retrieve_chunks(
    db: AsyncSession,
    tender_id: str,
    query: str,
    top_k: int = 5
) -> list[dict]:
    query_emb = _get_query_embedding(query)
    emb_str = "[" + ",".join(str(x) for x in query_emb) + "]"
    result = await db.execute(
        text("""
            SELECT chunk_text, chunk_index,
                   1 - (embedding <=> :emb::vector) AS similarity
            FROM tender_chunks
            WHERE tender_id = :tid
            ORDER BY embedding <=> :emb::vector
            LIMIT :k
        """),
        {"emb": emb_str, "tid": tender_id, "k": top_k}
    )
    rows = result.fetchall()
    return [
        {"text": r[0], "index": r[1], "similarity": round(r[2], 4)}
        for r in rows
    ]


async def answer_question(
    db: AsyncSession,
    tender_id: str,
    question: str,
) -> dict:
    chunks = await retrieve_chunks(db, tender_id, question, top_k=5)
    if not chunks:
        return {
            "answer": "No relevant content found in this tender document.",
            "sources": [],
            "confidence": 0.0,
        }

    context = "\n\n---\n\n".join(
        f"[Chunk {c['index']+1} | similarity: {c['similarity']}]\n{c['text']}"
        for c in chunks
    )

    from app.services.llm_service import call_llm
    system = (
        "You are an expert procurement analyst. "
        "Answer the question using ONLY the provided tender document excerpts. "
        "Be precise and cite which part of the document supports your answer. "
        "If the answer is not in the excerpts, say so clearly. "
        "Format: Answer first, then Source citation."
    )
    user = f"Question: {question}\n\nTender excerpts:\n{context}"

    answer = call_llm(system, user)
    avg_sim = sum(c["similarity"] for c in chunks) / len(chunks)

    return {
        "answer": answer,
        "sources": chunks,
        "confidence": round(avg_sim, 3),
        "chunks_used": len(chunks),
    }
