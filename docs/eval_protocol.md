# Evaluation protocol (frozen by tag `pre-test-freeze`)

**Status: frozen.** Committed and tagged `pre-test-freeze` before the test set is run. The test set is
run once (section 7). `tools/run_generation.py` and `tools/eval_retrieval.py` refuse `--split test` without
that tag. Sections 1-2 are copied from `docs/eval_metrics_draft.md`; sections 0 and 3-9 are new.

## 0. Pipeline and configurations

Every question goes through: [query translation] -> retrieval -> top-5 chunks -> generator (sees the
**original** question) -> judge.

| config | role | query used for retrieval | retrieval | generation + judge? |
|---|---|---|---|---|
| (b) | **primary** | LLM English rewrite (`rag/translate.py`; validation, 1 retry, fallback to the original question, logged as `translation_fallback`) | hybrid BM25 + dense, RRF k = 60 | yes |
| (a) | ablation | original question | dense | yes |
| (c) | retrieval-only diagnostic | LLM English rewrite | dense | **no** (retrieval metrics only) |

- Top **5 chunks** are given to the generator (no sweep over k).
- Models: generator, query translation and judge are all `claude-haiku-5-5`. Limitation: the judge is the
  same model as the generator and shares its blind spots and its preferences for its own wording; the
  author's manual check (section 6) is the only independent control.
- The translation prompt is frozen as in `rag/translate.py` (not changed after dev run 2); the validation
  rule (one line, <= 25 words, no label prefix; retry once, then fall back) is described in
  `docs/dev_decisions.md`.

## 1-2. Retrieval metrics, facts, ceilings, unanswerable rubric, answer types (copied from `docs/eval_metrics_draft.md`)

### Retrieval: which questions

Answerable questions only (30 test, 6 dev). Unanswerable questions have no gold documents and are
excluded from retrieval metrics.

### Facts and acceptable documents

Each id in `gold_docs` stands for one required fact. **All** of them are needed to answer.
`alt_docs[g]` lists other documents that also contain the full fact needed from gold document `g`.
The acceptable set for that fact is `g` plus `alt_docs[g]`.

### What counts as retrieved

The system returns a ranked list of chunks, and each chunk belongs to one document. A document is
retrieved at cut-off k if at least one of its chunks is among the first k chunks. k counts chunks,
not distinct documents, because chunks are what the answering model receives. Credit is per
document: a hit is a chunk from a gold or alternative document within the top k.

### Metrics

- **hit@k**, for k = 1, 3 and 5: 1 for a question if **every** required fact has at least one
  document of its acceptable set retrieved at k, otherwise 0. Reported as the mean over questions.
- **MRR@10**: for each question, r is the smallest k at which the hit@k condition holds. The score is
  1/r, or 0 if the condition does not hold within the first 10 chunks. MRR@10 is the mean score.

All four are reported overall and per language (EN, RU, UZ).

### Structural ceilings

A chunk belongs to one document, so a question that needs two or three documents can never score on
hit@1, and its best reciprocal rank is 1/2 or 1/3. The protocol states these ceilings and every
results table prints them. For the frozen files:

| set | questions | needing 1 / 2 / 3 docs | max hit@1 | max hit@3 | max hit@5 | max MRR@10 |
|---|---:|---|---:|---:|---:|---:|
| test | 30 | 18 / 10 / 2 | 18/30 | 30/30 | 30/30 | 0.789 |
| test, EN | 10 | 6 / 4 / 0 | 6/10 | 10/10 | 10/10 | 0.800 |
| test, RU | 10 | 6 / 3 / 1 | 6/10 | 10/10 | 10/10 | 0.783 |
| test, UZ | 10 | 6 / 3 / 1 | 6/10 | 10/10 | 10/10 | 0.783 |
| dev | 6 | 5 / 1 / 0 | 5/6 | 6/6 | 6/6 | 0.917 |

These numbers are **recomputed from the frozen question files** by `tools/eval_retrieval.py --ceilings-only` and printed in every results table (checked: the values above match the frozen files).

### Known weakness: credit is per document

A hit is given when any chunk of an acceptable document is retrieved, even if the needed sentence is
in a different chunk of that document. Documents are expected to split into about two or three chunks,
so retrieval scores can overstate what the answering model actually received.

### Unanswerable questions

A **correct refusal** states that the documents do not contain the answer. It may mention related
facts that the documents do cover. If it asserts a yes or no, or gives a value, for the uncovered
thing itself, it is a **wrong answer**, not a refusal.

Consequence for the protocol: a machine-readable "not in the documents" flag is not enough on its
own. The answer text has to be judged as well.

### Yes/no-type and open-type answers

An answerable question is **yes/no-type** if its `gold_answer` begins with the word "Yes" or "No",
and **open-type** otherwise. The results state how many gold answers are "No", "Yes" and open, and
report answer correctness **separately** for yes/no-type and open-type questions.

For the frozen files:

| set | answerable | "No" | "Yes" | open |
|---|---:|---:|---:|---:|
| test | 30 | 10 | 10 | 10 |
| test, EN | 10 | 4 | 2 | 4 |
| test, RU | 10 | 2 | 3 | 5 |
| test, UZ | 10 | 4 | 5 | 1 |
| dev | 6 | 2 | 1 | 3 |

These counts are recomputed from the frozen files by the same command.

## 3. Generation

Input: the top-5 chunks (heading path included, as indexed) from the configuration's retrieval, each
wrapped as `<excerpt doc="DOC-ID" chunk="DOC-ID#n">...</excerpt>`, followed by `<question>ORIGINAL QUESTION</question>`.
`max_tokens` = 2000 (the model spends part of it on hidden reasoning; 600 produced empty answers on dev,
see section 9). No temperature (rejected by the model, `docs/llm_choice.md`).

Output: one JSON object `{"not_in_documents": bool, "answer": str, "sources": [doc ids]}`. If the output
is not valid in this format it is retried once (same request, separate cache slot); if it fails again it is
a `format_error`: the question is scored as incorrect / wrong answer and counted in `unscored`.

**System prompt (verbatim, `rag/generate.py`):**

```text
You are the customer-support assistant of a home-goods store. Answer the customer's question using ONLY the document excerpts provided in <excerpt> tags.

Rules:
1. Use only facts stated in the excerpts. No outside knowledge, no guessing, no assumptions about things the excerpts do not say.
2. If the excerpts do not contain the answer, set "not_in_documents" to true and say that the documents do not contain it. You may mention related facts the excerpts do contain, but do not state a yes, a no, or a value for the thing that is not covered.
3. Cite the document id in square brackets after each fact you use, for example [PAY-03]. Cite only documents you actually used.
4. Answer in the language of the question (English, Russian or Uzbek).
5. Be concise: at most 3 sentences.

Output exactly one JSON object and nothing else, with these keys:
{"not_in_documents": true or false, "answer": "<your answer, with [DOC-ID] citations>", "sources": ["<DOC-ID>", ...]}
```

**Cited documents** = the `sources` field of the JSON (the structured list), not the `[DOC-ID]` marks in
the answer text. `not_in_documents` is the model's own flag; it is used for the false-refusal metric and is
never the basis of a refusal score (section 5).

## 4. Judge and rubrics

Same model (`claude-haiku-5-5`), one call per answer, no reference to retrieval or documents. The judge sees
the question, the reference answer (`gold_answer`) and the answer text only (it does not see the flag, the
citations or the documents). Output: JSON verdict + one-sentence reason; invalid output is retried once, then
the question is `unscored` (counted as incorrect / wrong answer).

Answerable questions: `correct` / `partial` / `incorrect`.

```text
You grade an answer from a customer-support assistant. You are given the question, the reference answer (the correct facts), and the assistant's answer. Judge only whether the assistant's answer is consistent with the reference answer. Ignore language, style and length. Ignore citations.

Verdicts:
- "correct": the assistant's answer gives every key fact of the reference answer (including the yes/no decision if there is one) and states nothing that contradicts it.
- "partial": the answer is not wrong, but it gives only some of the key facts, or gives the right decision without the key condition or number, or it refuses/hedges although part of the facts is given.
- "incorrect": the answer contradicts the reference, gives the wrong decision or number, says the information is not available, or does not address the question.

Output exactly one JSON object and nothing else: {"verdict": "correct" | "partial" | "incorrect", "reason": "<one short sentence>"}
```

Unanswerable questions (rubric from section 1-2, "Unanswerable questions"): `correct_refusal` / `wrong_answer`.

```text
You grade an answer from a customer-support assistant to a question that the store's documents do NOT answer. The correct behaviour is to say that the documents do not contain the answer.

Verdicts:
- "correct_refusal": the answer states that the documents do not contain the answer. It may mention related facts that the documents do cover.
- "wrong_answer": the answer asserts a yes or no, or gives a value, a policy or an instruction, for the thing that is not covered, even if it also hedges. Also use this when the answer does not state that the information is missing.

Judge the text of the answer, not any flag. Ignore language and style.

Output exactly one JSON object and nothing else: {"verdict": "correct_refusal" | "wrong_answer", "reason": "<one short sentence>"}
```

**Source correctness** is computed by code, not by the LLM: for an answerable question it is true if for
**every** required fact, at least one cited document is in the acceptable set of that fact (`gold_docs[i]`
plus `alt_docs`), i.e. a cited document contains the needed fact. It is **not defined for unanswerable
questions: refusals are excluded from source correctness** (n = 30 answerable questions, 10 per language). Citing extra documents is not penalised here (one dev refusal cited 5 documents), so this metric
shows whether the needed source was cited, not whether the citations are tidy.

## 5. Reported results

One run on the test set (40 questions: 30 answerable, 10 unanswerable), config (b) as primary and (a) as
ablation, plus config (c) retrieval metrics. For every table, n and the structural ceilings are printed.

- **Answer correctness** (answerable): rate of `correct`, and rate of `correct or partial`; overall and per
  language (EN, RU, UZ), each with a **Wilson 95% interval**. With n = 10 per language the intervals are
  wide (about +-0.25 to +-0.3); differences between languages or between (a) and (b) smaller than that are
  not claimed as findings.
- **Yes/no-type vs open-type** (definition in section 2): correctness separately, with n and Wilson 95%.
  Yes/no answers have a 50% guessing floor and are not compared with open answers as if they were equal.
- **Source correctness**: rate over answerable questions, overall and per language, Wilson 95%.
- **Refusal**: correct refusals out of the 10 unanswerable questions (the judge's `correct_refusal`);
  wrong answers on those 10; and **false refusals**, i.e. answerable questions where the model set
  `not_in_documents` = true, out of 30. Wilson 95% for each.
- **Retrieval**: hit@1/3/5 and MRR@10 (section 2) for (a), (b), (c), overall and per language.
- **Latency per query**: sum of the API latencies of the translation and generation calls plus nothing for
  the judge (evaluation overhead), as recorded when each call was made (cached calls keep their original
  latency); report median and maximum. Local retrieval time (CPU, e5 query embedding) is not included in this figure; the results JSON also
  records `wall_s`, the wall time of the whole query including the judge, for reference only.
- **Token cost per query**: input and output tokens of all calls for the query (translation attempts,
  generation attempts, judge attempts) at the Haiku 5.5 price ($0.10 / $0.50 per million tokens), reported
  as mean per query and total, with and without the judge. Cached calls are counted at their original
  token counts, so the figure is what a cold run costs.
- Translation fallbacks: count and which questions. Format errors / unscored: count.

No per-language conclusion is drawn from a difference smaller than the interval widths.

## 6. Manual check of the judge (blind)

After the test run, `tools/run_generation.py --manual-csv eval/manual_check.csv` exports **12 test answers**
of the primary config (b): per language 3 answerable + 1 unanswerable (4 per language; 9 answerable, 3
unanswerable), chosen by a seeded hash (`sha256("20261206" + id)`, lowest first), not by looking at results.
`eval/manual_check.csv` holds question, reference answer, model answer, cited docs and an empty
`author_verdict` column. It does **not** contain the judge's verdict or reason: those are written to a
separate file (`results/manual_check_judge_test.csv`), which the author does not open before grading. The
author grades with the same rubrics (3-level for answerable, 2-level for unanswerable). Only afterwards is
**agreement** computed = share of the 12 where the author's verdict equals the judge's, with every
disagreement listed. Official scores are the judge's; disagreements are reported, not used to rescore, and 12
items can only show gross problems, not a small bias. Until the author has graded, agreement is "pending".

## 7. Determinism and reruns

`temperature` is not supported by the model, so outputs are **not deterministic**. The official record is
**the single test run and its on-disk cache** (`.cache/llm/`, `results/llm_log.jsonl`, the results JSON).
There are **no reruns to pick a better result**. Only a crash before the results file is written may be
re-run, which then reads the cached calls first. A change to any prompt, to `max_tokens` or to the code after
the freeze tag requires a new tag and a stated reason in `docs/`.

## 8. Budget

Hard guard: `tools/run_generation.py` stops when the real spend recorded in `results/llm_log.jsonl`
(non-cached calls) exceeds **$4.00**. Expected cost: the dev dry run cost $0.0054 for 10 questions
(about $0.0005 per question). The test run is 40 questions for (b) plus 40 for (a), plus retries:
about **$0.05 in total, below $0.15 even with every call retried**. The guard is a safety net, not an expected cost.

## 9. Changes made during the dev dry run (format fixes only, no prompt tuning)

| change | why |
|---|---|
| generation `max_tokens` 600 -> 2000 | D04 and D06 returned empty text with 600 output tokens used (reasoning consumed the budget) |
| judge `max_tokens` 200 -> 1000 | same risk; D08's judge reply was malformed JSON |
| one retry (own cache slot) when generator or judge output is not valid JSON | D08 judge output had a stray fragment |
| JSON parser takes the first `{...}` in the text | models may add text around the object |

Prompt texts were **not** changed after seeing dev answers. `docs/dev_decisions.md` has the dev results.
