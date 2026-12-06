"""Demo web app: one question box -> answer in the question's language with clickable [DOC-ID] sources.

Runs the primary config (b): LLM query translation -> hybrid retrieval -> top-5 chunks -> answer.
    ANTHROPIC_API_KEY=... .venv/bin/uvicorn app.main:app
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

STATIC = Path(__file__).resolve().parent / "static"
TOP_K = 5
app = FastAPI(title="Support RAG demo (fictional company, demo data)")


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@lru_cache(maxsize=1)
def retriever():
    from rag.retriever import Retriever
    return Retriever()


def answer_question(question: str) -> dict:
    """The primary pipeline; the only function that needs the model and the API key (mocked in tests)."""
    from rag.generate import generate
    from rag.translate import to_english_query

    tr = to_english_query(question)
    hits = retriever().search(tr["query"], "hybrid", k=TOP_K)
    gen = generate(question, hits)
    parsed = gen["parsed"]
    if parsed is None:
        raise RuntimeError("the model returned an unusable answer")
    return {"answer": parsed["answer"], "not_in_documents": parsed["not_in_documents"],
            "cited": [str(s) for s in parsed["sources"]], "query": tr["query"],
            "translation_fallback": tr["translation_fallback"],
            "chunks": [{"chunk_id": h.chunk.chunk_id, "doc_id": h.chunk.doc_id, "title": h.chunk.title,
                        "text": h.chunk.text} for h in hits]}


@app.post("/api/ask")
def ask(body: Ask) -> dict:
    try:
        out = answer_question(body.question.strip())
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    # Only chunks that were really given to the model can be shown as sources.
    ids = set(re.findall(r"\[([A-Z]+-\d+)\]", out["answer"])) | set(out["cited"])
    out["sources"] = [c for c in out["chunks"] if c["doc_id"] in ids]
    return out


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")
