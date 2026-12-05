"""Query translation: the LLM rewrites every user question (any language) into a short English
search query used for retrieval. English questions pass through the same step.

The answering step still sees the ORIGINAL question. Calls are cached and token-logged by rag.llm.
"""

from __future__ import annotations

from . import llm

SYSTEM = (
    "You rewrite customer-support questions into a short English search query for a search "
    "engine over a home-goods store's help pages (orders, shipping, returns, payments, products). "
    "The question may be in English, Russian or Uzbek. Output only the query: English, at most "
    "15 words, keeping product names, numbers and key terms. Do not answer the question. "
    "The question is given inside <question> tags. Reply with exactly one line: the query itself, "
    "with no label, no quotes, no explanation and no notes."
)


def to_english_query(question: str) -> str:
    r = llm.call([{"role": "user", "content": f"<question>{question}</question>"}], system=SYSTEM, max_tokens=60,
                 purpose="query_translation")
    if r["status"] != 200:
        raise RuntimeError(f"query translation failed: {r.get('error')}: {r.get('error_message')}")
    query = r["text"].strip()
    if "\n" in query:
        raise RuntimeError(f"query translation returned more than one line: {query!r}")
    return query
