"""LLM judge (same model as the generator: a stated limitation). Prompt text is pre-registered in
docs/eval_protocol.md. Source correctness is NOT judged by the LLM: it is computed from the cited ids."""

from __future__ import annotations

from . import llm
from .generate import parse_json

SYSTEM_ANSWERABLE = """You grade an answer from a customer-support assistant. You are given the question, the reference answer (the correct facts), and the assistant's answer. Judge only whether the assistant's answer is consistent with the reference answer. Ignore language, style and length. Ignore citations.

Verdicts:
- "correct": the assistant's answer gives every key fact of the reference answer (including the yes/no decision if there is one) and states nothing that contradicts it.
- "partial": the answer is not wrong, but it gives only some of the key facts, or gives the right decision without the key condition or number, or it refuses/hedges although part of the facts is given.
- "incorrect": the answer contradicts the reference, gives the wrong decision or number, says the information is not available, or does not address the question.

Output exactly one JSON object and nothing else: {"verdict": "correct" | "partial" | "incorrect", "reason": "<one short sentence>"}"""

SYSTEM_UNANSWERABLE = """You grade an answer from a customer-support assistant to a question that the store's documents do NOT answer. The correct behaviour is to say that the documents do not contain the answer.

Verdicts:
- "correct_refusal": the answer states that the documents do not contain the answer. It may mention related facts that the documents do cover.
- "wrong_answer": the answer asserts a yes or no, or gives a value, a policy or an instruction, for the thing that is not covered, even if it also hedges. Also use this when the answer does not state that the information is missing.

Judge the text of the answer, not any flag. Ignore language and style.

Output exactly one JSON object and nothing else: {"verdict": "correct_refusal" | "wrong_answer", "reason": "<one short sentence>"}"""

VERDICTS = {True: {"correct", "partial", "incorrect"}, False: {"correct_refusal", "wrong_answer"}}


def judge(rec: dict, answer_text: str) -> dict:
    answerable = rec["answerable"]
    if answerable:
        user = (f"<question>{rec['question']}</question>\n<reference_answer>{rec['gold_answer']}</reference_answer>\n"
                f"<assistant_answer>{answer_text}</assistant_answer>")
        system = SYSTEM_ANSWERABLE
    else:
        user = f"<question>{rec['question']}</question>\n<assistant_answer>{answer_text}</assistant_answer>"
        system = SYSTEM_UNANSWERABLE
    calls = []
    for attempt in (0, 1):  # one retry (own cache slot) if the output is not a valid verdict
        r = llm.call([{"role": "user", "content": user}], system=system, max_tokens=1000,
                     purpose="judge", slot=attempt)
        if r["status"] != 200:
            raise RuntimeError(f"judge failed: {r.get('error')}: {r.get('error_message')}")
        calls.append(r)
        obj = parse_json(r["text"])
        verdict = obj.get("verdict") if obj else None
        if verdict in VERDICTS[answerable]:
            break
    return {"verdict": verdict if verdict in VERDICTS[answerable] else None,
            "reason": (obj or {}).get("reason", ""), "raw": r["text"], "calls": calls}
