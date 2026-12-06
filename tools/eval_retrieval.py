#!/usr/bin/env python3
"""Retrieval evaluation (Stage 2).

Usage:
    .venv/bin/python tools/eval_retrieval.py                 # dev set, configs a/b/c
    .venv/bin/python tools/eval_retrieval.py --ceilings-only # ceilings and answer types, no retrieval

The test split is refused unless the git tag `pre-test-freeze` exists (Stage 3).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag.metrics import MRR_K, answer_types, ceilings, retrieval_scores  # noqa: E402

FILES = {"dev": ROOT / "eval" / "dev_questions.jsonl", "test": ROOT / "eval" / "questions.jsonl"}
LANGS = ("en", "ru", "uz")


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def by_lang(records: list[dict], fn) -> dict:
    out = {"all": fn(records)}
    for lang in LANGS:
        out[lang] = fn([r for r in records if r["lang"] == lang])
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=FILES, default="dev")
    parser.add_argument("--ceilings-only", action="store_true")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    report: dict = {"ceilings": {}, "answer_types": {}}
    for split, path in FILES.items():
        recs = load(path)
        report["ceilings"][split] = by_lang(recs, ceilings)
        report["answer_types"][split] = by_lang(recs, answer_types)
    if args.ceilings_only:
        print(json.dumps(report, indent=2))
        return 0

    if args.split == "test":
        tags = subprocess.run(["git", "tag", "-l", "pre-test-freeze"], cwd=ROOT,
                              capture_output=True, text=True).stdout.split()
        if "pre-test-freeze" not in tags:
            sys.exit("refusing to run on the test split: tag pre-test-freeze does not exist")

    from rag.retriever import Retriever
    from rag.translate import to_english_query

    retriever = Retriever()
    records = load(FILES[args.split])
    report["split"] = args.split
    report["chunks"] = {"count": len(retriever.chunks),
                        "max_tokens_observed": max(c.n_tokens for c in retriever.chunks)}
    tr = {r["id"]: to_english_query(r["question"]) for r in records}
    translated = {i: t["query"] for i, t in tr.items()}
    report["translations"] = {r["id"]: {"lang": r["lang"], "question": r["question"], **tr[r["id"]]}
                              for r in records}
    report["translation_fallbacks"] = sum(t["translation_fallback"] for t in tr.values())
    # name -> (query source, retriever config). No refusal score gate (decided).
    configs = {"a_dense_original": ("original", "dense"),
               "b_hybrid_translated": ("translated", "hybrid"),
               "c_dense_translated": ("translated", "dense")}
    report["configs"] = {}
    for name, (source, config) in configs.items():
        rows, per_q = [], []
        for rec in records:
            query = rec["question"] if source == "original" else translated[rec["id"]]
            hits = retriever.search(query, config, k=MRR_K)
            rows.append((rec, [h.chunk.doc_id for h in hits]))
            per_q.append({"id": rec["id"], "lang": rec["lang"], "answerable": rec["answerable"],
                          "gold_docs": rec["gold_docs"], "query": query,
                          "translation_fallback": source == "translated" and tr[rec["id"]]["translation_fallback"],
                          "ranked_chunks": [h.chunk.chunk_id for h in hits]})
        scores = {"all": retrieval_scores(rows)}
        for lang in LANGS:
            scores[lang] = retrieval_scores([(r, d) for r, d in rows if r["lang"] == lang])
        report["configs"][name] = {"retrieval": scores, "questions": per_q}

    text = json.dumps(report, indent=2, ensure_ascii=False)
    out = args.out or ROOT / "results" / f"{args.split}_retrieval_translate_safeguard.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    for config, data in report["configs"].items():
        print(config, json.dumps(data["retrieval"]))
    print(f"wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
