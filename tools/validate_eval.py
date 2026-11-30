#!/usr/bin/env python3
"""Validate the evaluation question files against the corpus.

Usage:
    python tools/validate_eval.py                            # eval/*.jsonl (frozen files)
    python tools/validate_eval.py --eval-dir eval/drafts     # drafts under review

Exit code 0 means every check passed; 1 means at least one failed. Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

FIELDS = ("id", "lang", "question", "answerable", "gold_answer", "gold_docs", "alt_docs")
LANGS = ("en", "ru", "uz")
TEST_FILE = "questions.jsonl"
DEV_FILE = "dev_questions.jsonl"
# (answerable, lang) -> required number of test questions: 30 answerable + 10 unanswerable
TEST_SPLIT = {
    (True, "en"): 10, (True, "ru"): 10, (True, "uz"): 10,
    (False, "en"): 4, (False, "ru"): 3, (False, "uz"): 3,
}
DEV_ANSWERABLE, DEV_UNANSWERABLE = 6, 4


def load_corpus(corpus_dir: Path, errors: list[str]) -> set[str]:
    """Return the document ids, checking front matter and the checksum manifest."""
    ids: set[str] = set()
    files = sorted(corpus_dir.glob("*.md"))
    for path in files:
        if path.name == "README.md":
            continue
        match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
        found = re.search(r"^id:\s*(\S+)\s*$", match.group(1), re.M) if match else None
        if not found:
            errors.append(f"corpus/{path.name}: no id in front matter")
            continue
        doc_id = found.group(1)
        if doc_id != path.stem:
            errors.append(f"corpus/{path.name}: id {doc_id!r} does not match the file name")
        if doc_id in ids:
            errors.append(f"corpus/{path.name}: duplicate document id {doc_id!r}")
        ids.add(doc_id)
    if not ids:
        errors.append(f"no documents found in {corpus_dir}")

    manifest = corpus_dir / "MANIFEST.sha256"
    if not manifest.is_file():
        errors.append("corpus/MANIFEST.sha256 is missing")
        return ids
    listed: dict[str, str] = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if name in listed:
            errors.append(f"MANIFEST.sha256 lists {name!r} twice")
        listed[name] = digest
    actual = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    for name in sorted(set(listed) | set(actual)):
        if name not in listed:
            errors.append(f"corpus/{name} is not in MANIFEST.sha256")
        elif name not in actual:
            errors.append(f"MANIFEST.sha256 lists a missing file: {name!r}")
        elif listed[name] != actual[name]:
            errors.append(f"corpus/{name}: checksum differs from MANIFEST.sha256")
    return ids


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_id_list(value: object) -> bool:
    return (isinstance(value, list) and all(is_text(v) for v in value)
            and len(set(value)) == len(value))


def check_record(rec: object, where: str, doc_ids: set[str], errors: list[str]) -> bool:
    """Check one question. Return True if it is well formed enough to be counted."""
    if not isinstance(rec, dict):
        errors.append(f"{where}: not a JSON object")
        return False
    if set(rec) != set(FIELDS):
        errors.append(f"{where}: fields must be exactly {', '.join(FIELDS)}; "
                      f"missing {sorted(set(FIELDS) - set(rec))}, extra {sorted(set(rec) - set(FIELDS))}")
        return False
    before = len(errors)
    if not is_text(rec["id"]):
        errors.append(f"{where}: id must be a non-empty string")
    if rec["lang"] not in LANGS:
        errors.append(f"{where}: lang must be one of {', '.join(LANGS)}")
    if not is_text(rec["question"]):
        errors.append(f"{where}: question must be a non-empty string")
    if not isinstance(rec["answerable"], bool):
        errors.append(f"{where}: answerable must be true or false")
    gold, alt = rec["gold_docs"], rec["alt_docs"]
    if not is_id_list(gold):
        errors.append(f"{where}: gold_docs must be a list of distinct document ids")
    if not (isinstance(alt, dict) and all(is_id_list(v) and v for v in alt.values())):
        errors.append(f"{where}: alt_docs must map a gold doc id to a non-empty list of distinct ids")
    if len(errors) > before:
        return False

    if rec["answerable"]:
        if not is_text(rec["gold_answer"]):
            errors.append(f"{where}: answerable question needs a gold_answer")
        if not gold:
            errors.append(f"{where}: answerable question needs at least one gold doc")
    else:
        if rec["gold_answer"] is not None:
            errors.append(f"{where}: unanswerable question must have gold_answer null")
        if gold:
            errors.append(f"{where}: unanswerable question must have empty gold_docs")
        if alt:
            errors.append(f"{where}: unanswerable question must have empty alt_docs")
    for doc_id in gold:
        if doc_id not in doc_ids:
            errors.append(f"{where}: gold doc {doc_id!r} is not in the corpus")
    for key, others in alt.items():
        if key not in gold:
            errors.append(f"{where}: alt_docs key {key!r} is not one of gold_docs")
        if key in others:
            errors.append(f"{where}: alt_docs[{key!r}] repeats its own gold doc")
        for doc_id in others:
            if doc_id not in doc_ids:
                errors.append(f"{where}: alt doc {doc_id!r} is not in the corpus")
    return True


def load_questions(path: Path, doc_ids: set[str], errors: list[str]) -> list[dict]:
    if not path.is_file():
        errors.append(f"{path} is missing")
        return []
    records = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        where = f"{path.name}:{number}"
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{where}: invalid JSON ({exc.msg})")
            continue
        if check_record(rec, where, doc_ids, errors):
            records.append(rec)
    return records


def normalise(question: str) -> str:
    return " ".join(question.casefold().split())


def check_sets(test: list[dict], dev: list[dict], errors: list[str]) -> None:
    if len(test) != sum(TEST_SPLIT.values()):
        errors.append(f"{TEST_FILE}: {len(test)} valid questions, expected {sum(TEST_SPLIT.values())}")
    split = Counter((r["answerable"], r["lang"]) for r in test)
    for key, expected in TEST_SPLIT.items():
        if split[key] != expected:
            kind = "answerable" if key[0] else "unanswerable"
            errors.append(f"{TEST_FILE}: {split[key]} {kind} {key[1]!r} questions, expected {expected}")

    if len(dev) != DEV_ANSWERABLE + DEV_UNANSWERABLE:
        errors.append(f"{DEV_FILE}: {len(dev)} valid questions, "
                      f"expected {DEV_ANSWERABLE + DEV_UNANSWERABLE}")
    answerable = sum(r["answerable"] for r in dev)
    if (answerable, len(dev) - answerable) != (DEV_ANSWERABLE, DEV_UNANSWERABLE):
        errors.append(f"{DEV_FILE}: {answerable} answerable and {len(dev) - answerable} unanswerable, "
                      f"expected {DEV_ANSWERABLE} and {DEV_UNANSWERABLE}")
    missing = sorted(set(LANGS) - {r["lang"] for r in dev})
    if missing:
        errors.append(f"{DEV_FILE}: no questions in {missing}")

    for value, count in Counter(r["id"] for r in test + dev).items():
        if count > 1:
            errors.append(f"duplicate id {value!r} ({count} times)")
    for name, rows in ((TEST_FILE, test), (DEV_FILE, dev)):
        for value, count in Counter(normalise(r["question"]) for r in rows).items():
            if count > 1:
                errors.append(f"{name}: duplicate question {value!r}")
    shared = {normalise(r["question"]) for r in test} & {normalise(r["question"]) for r in dev}
    for value in sorted(shared):
        errors.append(f"test and dev share a question: {value!r}")


def validate(eval_dir: Path, corpus_dir: Path) -> tuple[list[str], str]:
    errors: list[str] = []
    doc_ids = load_corpus(corpus_dir, errors)
    test = load_questions(eval_dir / TEST_FILE, doc_ids, errors)
    dev = load_questions(eval_dir / DEV_FILE, doc_ids, errors)
    check_sets(test, dev, errors)
    summary = (f"{len(doc_ids)} documents, {len(test)} test questions, {len(dev)} dev questions")
    return errors, summary


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--eval-dir", type=Path, default=root / "eval")
    parser.add_argument("--corpus-dir", type=Path, default=root / "corpus")
    args = parser.parse_args(argv)
    errors, summary = validate(args.eval_dir, args.corpus_dir)
    for error in errors:
        print(f"ERROR: {error}")
    print(f"{'FAILED' if errors else 'OK'}: {summary}, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
