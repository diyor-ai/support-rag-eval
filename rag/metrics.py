"""Retrieval metrics as defined in docs/eval_metrics_draft.md, plus the refusal-gate threshold rule."""

from __future__ import annotations

from collections import Counter

KS = (1, 3, 5)
MRR_K = 10


def facts(rec: dict) -> list[set[str]]:
    """One acceptable-document set per required fact."""
    return [{g, *rec["alt_docs"].get(g, [])} for g in rec["gold_docs"]]


def first_full_hit(rec: dict, ranked_doc_ids: list[str]) -> int | None:
    """Smallest k (counting chunks) at which every fact has a retrieved acceptable document."""
    needed = facts(rec)
    seen: set[str] = set()
    for k, doc_id in enumerate(ranked_doc_ids, 1):
        seen.add(doc_id)
        if all(seen & s for s in needed):
            return k
    return None


def retrieval_scores(rows: list[tuple[dict, list[str]]]) -> dict:
    """rows: (question record, doc id of each ranked chunk). Answerable questions only."""
    rows = [(r, d) for r, d in rows if r["answerable"]]
    out: dict = {"n": len(rows)}
    if not rows:
        return out
    ranks = [first_full_hit(r, d) for r, d in rows]
    for k in KS:
        out[f"hit@{k}"] = sum(1 for x in ranks if x is not None and x <= k) / len(rows)
    out[f"mrr@{MRR_K}"] = sum(1 / x for x in ranks if x is not None and x <= MRR_K) / len(rows)
    return out


def ceilings(records: list[dict]) -> dict:
    """Best possible scores when a chunk belongs to one document (a question needing n facts
    from n different documents needs at least n chunks)."""
    rows = [r for r in records if r["answerable"]]
    need = [len(r["gold_docs"]) for r in rows]
    n = len(rows)
    out = {"n": n, "needing": dict(sorted(Counter(need).items()))}
    for k in KS:
        out[f"max hit@{k}"] = f"{sum(1 for x in need if x <= k)}/{n}"
    out[f"max mrr@{MRR_K}"] = round(sum(1 / x for x in need) / n, 3) if n else None
    return out


def answer_types(records: list[dict]) -> dict:
    rows = [r for r in records if r["answerable"]]
    kinds = Counter(r["gold_answer"].split()[0].strip(".,:;").title()
                    if r["gold_answer"].split()[0].strip(".,:;").lower() in ("yes", "no") else "open"
                    for r in rows)
    return {"answerable": len(rows), "No": kinds["No"], "Yes": kinds["Yes"], "open": kinds["open"]}


def choose_threshold(answerable: list[float], unanswerable: list[float]) -> dict:
    """Refusal gate: refuse when the gate score is below the threshold.

    Candidates are the midpoints between consecutive distinct observed scores. The chosen threshold
    maximises balanced accuracy (mean of: share of answerable questions passed, share of
    unanswerable questions refused). Ties go to the LOWEST candidate, because a wrongly refused
    answerable question cannot be recovered, while the answering model can still refuse an
    unanswerable question that passes the gate.
    """
    values = sorted(set(answerable + unanswerable))
    candidates = [values[0] - 1e-9] + [(a + b) / 2 for a, b in zip(values, values[1:])]
    best = None
    for t in candidates:
        passed = sum(s >= t for s in answerable) / len(answerable)
        refused = sum(s < t for s in unanswerable) / len(unanswerable)
        bal = (passed + refused) / 2
        if best is None or bal > best["balanced_accuracy"] + 1e-12:
            best = {"threshold": t, "balanced_accuracy": bal,
                    "answerable_passed": passed, "unanswerable_refused": refused}
    return best
