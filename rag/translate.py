"""Query translation: the LLM rewrites every user question (any language) into a short English
search query used for retrieval. English questions pass through the same step.

The answering step still sees the ORIGINAL question. Calls are cached and token-logged by rag.llm.
"""

from __future__ import annotations

import re

from . import llm

SYSTEM = (
    "You rewrite customer-support questions into a short English search query for a search "
    "engine over a home-goods store's help pages (orders, shipping, returns, payments, products). "
    "The question may be in English, Russian or Uzbek. Output only the query: English, at most "
    "15 words, keeping product names, numbers and key terms. Do not answer the question. "
    "The question is given inside <question> tags. Reply with exactly one line: the query itself, "
    "with no label, no quotes, no explanation and no notes."
)


MAX_WORDS = 25
# A leading label such as "Uzbek:", "Translation:", "Query:", "Question (Uzbek):" (generic, not tuned to dev answers).
LABEL = re.compile(r"^\W*(uzbek|russian|english|translation|translated|query|question|answer|output|search)\b[^:\n]{0,30}:",
                   re.IGNORECASE)


def validate(query: str) -> str | None:
    """Returns None if the query is acceptable, else the reason it is not."""
    if not query:
        return "empty"
    if "\n" in query:
        return "more than one line"
    if len(query.split()) > MAX_WORDS:
        return f"more than {MAX_WORDS} words"
    if LABEL.match(query):
        return "label prefix"
    return None


def usage(r: dict) -> dict:
    return {"input_tokens": r["input_tokens"], "output_tokens": r["output_tokens"],
            "latency_s": r.get("latency_s"), "cached": r["cached"]}


def to_english_query(question: str) -> dict:
    """Returns {"query", "translation_fallback", "attempts", "rejected"}.

    The same prompt is sent up to twice (the retry has its own cache slot). If both outputs fail
    validation, the ORIGINAL question is used for retrieval and translation_fallback is True.
    """
    rejected, calls = [], []
    for attempt in (0, 1):
        r = llm.call([{"role": "user", "content": f"<question>{question}</question>"}], system=SYSTEM,
                     max_tokens=60, purpose="query_translation", slot=attempt)
        if r["status"] != 200:
            raise RuntimeError(f"query translation failed: {r.get('error')}: {r.get('error_message')}")
        calls.append(usage(r))
        query = r["text"].strip()
        reason = validate(query)
        if reason is None:
            return {"query": query, "translation_fallback": False, "attempts": attempt + 1, "rejected": rejected, "calls": calls}
        rejected.append({"output": query, "reason": reason})
    return {"query": question, "translation_fallback": True, "attempts": 2, "rejected": rejected, "calls": calls}
