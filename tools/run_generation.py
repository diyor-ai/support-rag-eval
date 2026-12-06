#!/usr/bin/env python3
"""Stage 3: generation + judge (docs/eval_protocol.md).

Usage:
    .venv/bin/python tools/run_generation.py --split dev [--config b|a]
    .venv/bin/python tools/run_generation.py --split test      # refused unless tag pre-test-freeze exists

Config b (primary): translated query, hybrid retrieval. Config a (ablation): original question, dense.
Config c is retrieval-only (tools/eval_retrieval.py) and has no generation.
Top-5 chunks go to the generator, which always sees the ORIGINAL question.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag import llm  # noqa: E402
from rag.metrics import facts  # noqa: E402
from rag.translate import usage  # noqa: E402

FILES = {"dev": ROOT / "eval" / "dev_questions.jsonl", "test": ROOT / "eval" / "questions.jsonl"}
CONFIGS = {"b": ("translated", "hybrid"), "a": ("original", "dense")}
LANGS = ("en", "ru", "uz")
TOP_K = 5
PRICE_IN, PRICE_OUT = 0.10 / 1e6, 0.50 / 1e6  # claude-haiku-5-5, docs/llm_choice.md
BUDGET_USD = 4.00
MANUAL_SEED = "20261206"


def cost(calls: list[dict]) -> float:
    return sum(c["input_tokens"] * PRICE_IN + c["output_tokens"] * PRICE_OUT for c in calls)


def spent_usd() -> float:
    """Real spend so far: non-cached calls in the token log."""
    if not llm.LOG_PATH.is_file():
        return 0.0
    rows = [json.loads(x) for x in llm.LOG_PATH.read_text(encoding="utf-8").splitlines()]
    return cost([r for r in rows if not r["cached"] and r["status"] == 200])


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def answer_type(rec: dict) -> str:
    if not rec["answerable"]:
        return "unanswerable"
    return "yes/no" if rec["gold_answer"].split()[0].strip(".,:;").lower() in ("yes", "no") else "open"


def run_question(rec, retriever, config, to_english_query, generate, judge) -> dict:
    source, retrieval = CONFIGS[config]
    calls: list[dict] = []
    t0 = time.perf_counter()
    tr = None
    query = rec["question"]
    if source == "translated":
        tr = to_english_query(rec["question"])
        query = tr["query"]
        calls += tr["calls"]
    hits = retriever.search(query, retrieval, k=TOP_K)
    gen = generate(rec["question"], hits)
    calls += [usage(c) for c in gen["calls"]]
    n_gen = len(calls)
    parsed = gen["parsed"]
    answer_text = parsed["answer"] if parsed else gen["raw"]
    cited = sorted({str(s) for s in parsed["sources"]}) if parsed else []
    j = judge(rec, answer_text)
    calls += [usage(c) for c in j["calls"]]
    # Latency of a query = sum of the recorded API latencies of its calls (cache stores the original
    # latency) + local retrieval time; the judge is evaluation overhead and is excluded.
    retrieval_s = time.perf_counter() - t0  # wall time of this query, informational
    pipeline_latency = sum(c["latency_s"] or 0 for c in calls[:n_gen])
    source_correct = None
    if rec["answerable"]:
        source_correct = all(set(cited) & s for s in facts(rec))
    return {
        "id": rec["id"], "lang": rec["lang"], "answerable": rec["answerable"], "type": answer_type(rec),
        "question": rec["question"], "gold_answer": rec["gold_answer"], "gold_docs": rec["gold_docs"],
        "query": query, "translation_fallback": bool(tr and tr["translation_fallback"]),
        "retrieved_chunks": [h.chunk.chunk_id for h in hits],
        "not_in_documents": parsed["not_in_documents"] if parsed else None,
        "answer": answer_text, "cited_docs": cited, "format_error": gen["format_error"],
        "verdict": j["verdict"], "judge_reason": j["reason"], "judge_raw": j["raw"] if j["verdict"] is None else None,
        "source_correct": source_correct,
        "generation_attempts": len(gen["calls"]), "judge_attempts": len(j["calls"]),
        "pipeline_latency_s": round(pipeline_latency, 3), "wall_s": round(retrieval_s, 3),
        "input_tokens": sum(c["input_tokens"] for c in calls), "output_tokens": sum(c["output_tokens"] for c in calls),
        "cost_usd": round(cost(calls), 6),
    }


def rate(rows: list[dict], pred) -> dict:
    k = sum(1 for r in rows if pred(r))
    lo, hi = wilson(k, len(rows))
    return {"k": k, "n": len(rows), "rate": round(k / len(rows), 3) if rows else None,
            "wilson95": [round(lo, 3), round(hi, 3)]}


def summarize(rows: list[dict]) -> dict:
    out: dict = {}
    groups = {"all": rows, **{lang: [r for r in rows if r["lang"] == lang] for lang in LANGS}}
    ans = lambda rs: [r for r in rs if r["answerable"]]  # noqa: E731
    for name, rs in groups.items():
        a = ans(rs)
        out[name] = {
            "correct": rate(a, lambda r: r["verdict"] == "correct"),
            "correct_or_partial": rate(a, lambda r: r["verdict"] in ("correct", "partial")),
            "source_correct": rate(a, lambda r: r["source_correct"]),
            "yes_no_correct": rate([r for r in a if r["type"] == "yes/no"], lambda r: r["verdict"] == "correct"),
            "open_correct": rate([r for r in a if r["type"] == "open"], lambda r: r["verdict"] == "correct"),
            "refusal_correct": rate([r for r in rs if not r["answerable"]], lambda r: r["verdict"] == "correct_refusal"),
            "wrong_answer_on_unanswerable": rate([r for r in rs if not r["answerable"]],
                                                 lambda r: r["verdict"] == "wrong_answer"),
            "false_refusal_on_answerable": rate(a, lambda r: r["not_in_documents"] is True),
            "unscored": sum(1 for r in rs if r["verdict"] is None or r["format_error"]),
        }
    lat = sorted(r["pipeline_latency_s"] for r in rows)
    out["latency_s"] = {"median": lat[len(lat) // 2], "max": lat[-1]} if lat else {}
    out["cost_usd"] = {"total": round(sum(r["cost_usd"] for r in rows), 5),
                       "per_query_mean": round(sum(r["cost_usd"] for r in rows) / len(rows), 6) if rows else None,
                       "input_tokens_mean": round(sum(r["input_tokens"] for r in rows) / len(rows), 1),
                       "output_tokens_mean": round(sum(r["output_tokens"] for r in rows) / len(rows), 1)}
    return out


def manual_sample(rows: list[dict]) -> list[dict]:
    """Per language: 1 unanswerable + 3 answerable (12 total, 3 unanswerable); chosen by a seeded hash."""
    key = lambda r: hashlib.sha256((MANUAL_SEED + r["id"]).encode()).hexdigest()  # noqa: E731
    pick = []
    for lang in LANGS:
        rs = [r for r in rows if r["lang"] == lang]
        pick += sorted([r for r in rs if not r["answerable"]], key=key)[:1]
        pick += sorted([r for r in rs if r["answerable"]], key=key)[:3]
    return pick


def export_manual(rows: list[dict], path: Path, judge_path: Path) -> None:
    """Blind sheet for the author (no judge output) + a separate file with the judge's verdicts."""
    import csv
    sample = manual_sample(rows)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "lang", "answerable", "question", "gold_answer", "answer", "cited_docs", "author_verdict"])
        for r in sample:
            w.writerow([r["id"], r["lang"], r["answerable"], r["question"], r["gold_answer"] or "", r["answer"],
                        " ".join(r["cited_docs"]), ""])
    with judge_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "judge_verdict", "judge_reason"])
        for r in sample:
            w.writerow([r["id"], r["verdict"], r["judge_reason"]])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=FILES, default="dev")
    ap.add_argument("--config", choices=CONFIGS, default="b")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--manual-csv", type=Path, default=None)
    args = ap.parse_args()
    if args.split == "test":
        tags = subprocess.run(["git", "tag", "-l", "pre-test-freeze"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        if "pre-test-freeze" not in tags:
            sys.exit("refusing to run on the test split: tag pre-test-freeze does not exist")

    from rag.generate import generate
    from rag.judge import judge
    from rag.retriever import Retriever
    from rag.translate import to_english_query

    retriever = Retriever()
    records = load(FILES[args.split])
    rows = []
    for rec in records:
        if spent_usd() > BUDGET_USD:
            sys.exit(f"budget guard: spent more than ${BUDGET_USD:.2f}; stopping")
        rows.append(run_question(rec, retriever, args.config, to_english_query, generate, judge))
        print(f"{rec['id']} {rec['lang']} verdict={rows[-1]['verdict']} cited={rows[-1]['cited_docs']}", flush=True)
    report = {"split": args.split, "config": args.config, "top_k": TOP_K, "summary": summarize(rows),
              "spent_usd_real_total": round(spent_usd(), 5), "questions": rows}
    out = args.out or ROOT / "results" / f"{args.split}_generation_{args.config}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.manual_csv:
        export_manual(rows, args.manual_csv, ROOT / "results" / f"manual_check_judge_{args.split}.csv")
    print(f"wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
