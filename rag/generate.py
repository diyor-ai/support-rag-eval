"""Answer generation: top-5 chunks + the ORIGINAL question -> structured JSON answer.

The prompt text below is the one pre-registered in docs/eval_protocol.md. Keep them identical.
"""

from __future__ import annotations

import json
import re

from . import llm

SYSTEM = """You are the customer-support assistant of a home-goods store. Answer the customer's question using ONLY the document excerpts provided in <excerpt> tags.

Rules:
1. Use only facts stated in the excerpts. No outside knowledge, no guessing, no assumptions about things the excerpts do not say.
2. If the excerpts do not contain the answer, set "not_in_documents" to true and say that the documents do not contain it. You may mention related facts the excerpts do contain, but do not state a yes, a no, or a value for the thing that is not covered.
3. Cite the document id in square brackets after each fact you use, for example [PAY-03]. Cite only documents you actually used.
4. Answer in the language of the question (English, Russian or Uzbek).
5. Be concise: at most 3 sentences.

Output exactly one JSON object and nothing else, with these keys:
{"not_in_documents": true or false, "answer": "<your answer, with [DOC-ID] citations>", "sources": ["<DOC-ID>", ...]}"""


def build_user(question: str, hits) -> str:
    excerpts = "\n\n".join(f'<excerpt doc="{h.chunk.doc_id}" chunk="{h.chunk.chunk_id}">\n{h.chunk.text}\n</excerpt>'
                           for h in hits)
    return f"{excerpts}\n\n<question>{question}</question>"


def parse_json(text: str) -> dict | None:
    """First JSON object in `text` (tolerates a code fence around it); None if there is none."""
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def generate(question: str, hits) -> dict:
    """Up to two attempts (same request, own cache slot) if the output is not the required JSON."""
    calls = []
    for attempt in (0, 1):
        r = llm.call([{"role": "user", "content": build_user(question, hits)}], system=SYSTEM,
                     max_tokens=2000, purpose="generation", slot=attempt)
        if r["status"] != 200:
            raise RuntimeError(f"generation failed: {r.get('error')}: {r.get('error_message')}")
        calls.append(r)
        obj = parse_json(r["text"])
        ok = (obj is not None and isinstance(obj.get("not_in_documents"), bool)
              and isinstance(obj.get("answer"), str) and isinstance(obj.get("sources"), list))
        if ok:
            break
    return {"raw": r["text"], "parsed": obj if ok else None, "format_error": not ok, "calls": calls}
