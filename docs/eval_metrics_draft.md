# Evaluation metrics (draft)

**DRAFT, not pre-registered.** The Stage 3 protocol (`docs/eval_protocol.md`) will copy this text.
It currently covers retrieval, the unanswerable rubric and the answer-type split. Source, latency and
cost metrics and the three-level answer rubric are defined in the protocol.

## Retrieval: which questions

Answerable questions only (30 test, 6 dev). Unanswerable questions have no gold documents and are
excluded from retrieval metrics.

## Facts and acceptable documents

Each id in `gold_docs` stands for one required fact. **All** of them are needed to answer.
`alt_docs[g]` lists other documents that also contain the full fact needed from gold document `g`.
The acceptable set for that fact is `g` plus `alt_docs[g]`.

## What counts as retrieved

The system returns a ranked list of chunks, and each chunk belongs to one document. A document is
retrieved at cut-off k if at least one of its chunks is among the first k chunks. k counts chunks,
not distinct documents, because chunks are what the answering model receives. Credit is per
document: a hit is a chunk from a gold or alternative document within the top k.

## Metrics

- **hit@k**, for k = 1, 3 and 5: 1 for a question if **every** required fact has at least one
  document of its acceptable set retrieved at k, otherwise 0. Reported as the mean over questions.
- **MRR@10**: for each question, r is the smallest k at which the hit@k condition holds. The score is
  1/r, or 0 if the condition does not hold within the first 10 chunks. MRR@10 is the mean score.

All four are reported overall and per language (EN, RU, UZ).

## Structural ceilings

A chunk belongs to one document, so a question that needs two or three documents can never score on
hit@1, and its best reciprocal rank is 1/2 or 1/3. The protocol states these ceilings and every
results table prints them. For the drafts as of commit `bb01860`:

| set | questions | needing 1 / 2 / 3 docs | max hit@1 | max hit@3 | max hit@5 | max MRR@10 |
|---|---:|---|---:|---:|---:|---:|
| test | 30 | 18 / 10 / 2 | 18/30 | 30/30 | 30/30 | 0.789 |
| test, EN | 10 | 6 / 4 / 0 | 6/10 | 10/10 | 10/10 | 0.800 |
| test, RU | 10 | 6 / 3 / 1 | 6/10 | 10/10 | 10/10 | 0.783 |
| test, UZ | 10 | 6 / 3 / 1 | 6/10 | 10/10 | 10/10 | 0.783 |
| dev | 6 | 5 / 1 / 0 | 5/6 | 6/6 | 6/6 | 0.917 |

These numbers must be recomputed on the frozen question files.

## Known weakness: credit is per document

A hit is given when any chunk of an acceptable document is retrieved, even if the needed sentence is
in a different chunk of that document. Documents are expected to split into about two or three chunks,
so retrieval scores can overstate what the answering model actually received.

## Unanswerable questions

A **correct refusal** states that the documents do not contain the answer. It may mention related
facts that the documents do cover. If it asserts a yes or no, or gives a value, for the uncovered
thing itself, it is a **wrong answer**, not a refusal.

Consequence for the protocol: a machine-readable "not in the documents" flag is not enough on its
own. The answer text has to be judged as well.

## Yes/no-type and open-type answers

An answerable question is **yes/no-type** if its `gold_answer` begins with the word "Yes" or "No",
and **open-type** otherwise. The results state how many gold answers are "No", "Yes" and open, and
report answer correctness **separately** for yes/no-type and open-type questions.

For the drafts as of commit `bb01860`:

| set | answerable | "No" | "Yes" | open |
|---|---:|---:|---:|---:|
| test | 30 | 17 | 3 | 10 |
| test, EN | 10 | 6 | 0 | 4 |
| test, RU | 10 | 4 | 1 | 5 |
| test, UZ | 10 | 7 | 2 | 1 |
| dev | 6 | 3 | 0 | 3 |

These counts must be recomputed on the frozen question files.
