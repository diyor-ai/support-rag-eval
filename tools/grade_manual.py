#!/usr/bin/env python3
"""Interactive blind grader for eval/manual_check.csv (protocol section 6).

    .venv/bin/python tools/grade_manual.py

Reads only eval/manual_check.csv; never opens any judge output. Shows each item (question, gold answer,
bot answer, cited docs) and asks for a label:

    answerable:    c = correct   p = partial   i = incorrect
    unanswerable:  r = correct_refusal   w = wrong_answer
    any item:      b = back one item   q = quit (progress is already saved)

author_verdict is written back to the CSV after every answer (atomic replace); all other columns are kept
as they are. Starts at the first ungraded item; going back shows the saved label and lets you change it.
"""

from __future__ import annotations

import csv
import os
import shutil
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "eval" / "manual_check.csv"

KEYS = {
    True: {"c": "correct", "p": "partial", "i": "incorrect"},
    False: {"r": "correct_refusal", "w": "wrong_answer"},
}
PROMPT = {
    True: "[c]orrect  [p]artial  [i]ncorrect",
    False: "[r] correct_refusal  [w] wrong_answer",
}


def load() -> tuple[list[str], list[dict]]:
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    if "author_verdict" not in fields:
        sys.exit(f"{CSV_PATH} has no author_verdict column")
    return fields, rows


def save(fields: list[str], rows: list[dict]) -> None:
    tmp = CSV_PATH.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, CSV_PATH)


def is_answerable(row: dict) -> bool:
    v = row["answerable"].strip().lower()
    if v not in ("true", "false"):
        sys.exit(f"{row['id']}: unexpected answerable value {row['answerable']!r}")
    return v == "true"


def block(label: str, text: str, width: int) -> str:
    body = "\n".join(
        textwrap.fill(par, width=width - 4, initial_indent="    ", subsequent_indent="    ") if par.strip() else ""
        for par in (text or "").splitlines() or [""]
    )
    return f"{label}\n{body}"


def show(i: int, rows: list[dict]) -> None:
    row = rows[i]
    width = min(shutil.get_terminal_size((100, 24)).columns, 110)
    ans = is_answerable(row)
    gold = row["gold_answer"] if ans else "UNANSWERABLE — not in the documents"
    done = sum(bool(r["author_verdict"].strip()) for r in rows)
    print("\033[2J\033[H", end="")  # clear screen
    print("=" * width)
    print(f"Item {i + 1}/{len(rows)}   id: {row['id']}   language: {row['lang']}   "
          f"{'answerable' if ans else 'UNANSWERABLE'}   graded so far: {done}/{len(rows)}")
    print("=" * width)
    print(block("QUESTION:", row["question"], width))
    print()
    print(block("GOLD ANSWER:", gold, width))
    print()
    print(block("BOT ANSWER:", row["answer"], width))
    print()
    print(f"CITED DOCS: {row['cited_docs'] or '(none)'}")
    print("-" * width)
    if row["author_verdict"].strip():
        print(f"Current label: {row['author_verdict']}")


def main() -> int:
    fields, rows = load()
    if not rows:
        sys.exit("no rows")
    i = next((k for k, r in enumerate(rows) if not r["author_verdict"].strip()), 0)
    while 0 <= i < len(rows):
        show(i, rows)
        keys = KEYS[is_answerable(rows[i])]
        while True:
            try:
                key = input(f"{PROMPT[is_answerable(rows[i])]}   [b]ack  [q]uit > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\nQuit. Saved labels are kept.")
                return 0
            if key == "q":
                print("Quit. Saved labels are kept.")
                return 0
            if key == "b":
                if i == 0:
                    print("Already at the first item.")
                    continue
                i -= 1
                break
            if key in keys:
                rows[i]["author_verdict"] = keys[key]
                save(fields, rows)
                i += 1
                break
            print(f"Invalid key {key!r}. Allowed: {', '.join(keys)}, b, q")
    missing = [r["id"] for r in rows if not r["author_verdict"].strip()]
    print("\033[2J\033[H", end="")
    print(f"Done. Saved to {CSV_PATH.relative_to(ROOT)}.")
    if missing:
        print(f"Still ungraded: {', '.join(missing)}  (run again to finish)")
    else:
        print("All 12 items graded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
