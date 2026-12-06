"""Unit tests. No API calls, no model downloads."""
import csv
import json
from pathlib import Path

from rag import generate, judge, translate
from rag.metrics import first_full_hit, retrieval_scores
from tools import make_tables, run_generation

ROOT = Path(__file__).resolve().parent.parent


def test_translation_validation():
    assert translate.validate("student discount available") is None
    assert translate.validate("") == "empty"
    assert translate.validate("a\nb") == "more than one line"
    assert translate.validate(" ".join(["w"] * 26)) == "more than 25 words"
    assert translate.validate(" ".join(["w"] * 25)) is None
    for bad in ('Uzbek: "can I pay cash"', "Translation: cash", "Query: cash", "Question (Uzbek): cash"):
        assert translate.validate(bad) == "label prefix", bad
    assert translate.validate("Can I query the order status") is None  # a label needs the colon


def test_translation_fallback_after_two_bad_outputs(monkeypatch):
    outs = iter(['Uzbek: "x"', "two\nlines"])
    monkeypatch.setattr(translate.llm, "call", lambda *a, **k: {
        "status": 200, "text": next(outs), "input_tokens": 1, "output_tokens": 1, "cached": False})
    r = translate.to_english_query("Savol?")
    assert r["translation_fallback"] and r["query"] == "Savol?" and r["attempts"] == 2


def test_parse_json_tolerates_fence_and_text():
    assert generate.parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert generate.parse_json("no json") is None
    assert generate.parse_json('{"a": ') is None


def test_judge_verdict_sets():
    assert judge.VERDICTS[True] == {"correct", "partial", "incorrect"}
    assert judge.VERDICTS[False] == {"correct_refusal", "wrong_answer"}


def test_hit_requires_every_fact():
    rec = {"gold_docs": ["A", "B"], "alt_docs": {"B": ["C"]}, "answerable": True}
    assert first_full_hit(rec, ["A", "X", "C"]) == 3
    assert first_full_hit(rec, ["A", "A", "X"]) is None
    assert retrieval_scores([(rec, ["A", "B"])])["hit@3"] == 1.0


def test_wilson_known_values():
    lo, hi = make_tables.wilson(5, 10)
    assert round(lo, 3) == 0.237 and round(hi, 3) == 0.763
    assert make_tables.wilson(0, 10)[0] == 0.0 and make_tables.wilson(10, 10)[1] == 1.0
    assert run_generation.wilson(5, 10) == make_tables.wilson(5, 10)


def test_manual_sample_is_stratified_and_deterministic():
    rows = [json.loads(x) for x in (ROOT / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    pick = run_generation.manual_sample(rows)
    assert pick == run_generation.manual_sample(list(reversed(rows)))
    assert len(pick) == 12 and sum(not r["answerable"] for r in pick) == 3
    assert {lang: sum(r["lang"] == lang for r in pick) for lang in ("en", "ru", "uz")} == {"en": 4, "ru": 4, "uz": 4}


def test_manual_csv_is_blind():
    with (ROOT / "eval" / "manual_check.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 12
    assert not any("judge" in k or "verdict" == k for k in rows[0])



def test_frozen_question_files():
    for name, n, ans in (("questions.jsonl", 40, 30), ("dev_questions.jsonl", 10, 6)):
        rows = [json.loads(x) for x in (ROOT / "eval" / name).read_text(encoding="utf-8").splitlines()]
        assert len(rows) == n and sum(r["answerable"] for r in rows) == ans
