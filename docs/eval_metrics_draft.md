# Retrieval metrics (draft)

**DRAFT, not pre-registered.** The Stage 3 protocol (`docs/eval_protocol.md`) will copy this text.
Answer, source, refusal, latency and cost metrics are defined there, not here.

## Which questions

Answerable questions only (30 test, 6 dev). Unanswerable questions have no gold documents and are
excluded from retrieval metrics.

## Facts and acceptable documents

Each id in `gold_docs` stands for one required fact. **All** of them are needed to answer.
`alt_docs[g]` lists other documents that also contain the full fact needed from gold document `g`.
The acceptable set for that fact is `g` plus `alt_docs[g]`.

## What counts as retrieved

The system returns a ranked list of chunks, and each chunk belongs to one document. A document is
retrieved at cut-off k if at least one of its chunks is among the first k chunks. k counts chunks,
not distinct documents, because chunks are what the answering model receives.

## Metrics

- **hit@k**, for k = 1, 3 and 5: 1 for a question if **every** required fact has at least one
  document of its acceptable set retrieved at k, otherwise 0. Reported as the mean over questions.
- **MRR**: for each question, r is the smallest k at which the hit@k condition holds. The score is
  1/r, or 0 if the condition does not hold within the first 10 chunks. MRR is the mean score.

All four are reported overall and per language (EN, RU, UZ).

## Structural ceilings

A chunk belongs to one document, so a question that needs two or three documents can never score on
hit@1, and its best reciprocal rank is 1/2 or 1/3. For the current drafts:

| set | questions | needing 1 / 2 / 3 docs | max hit@1 | max hit@3 | max hit@5 | max MRR |
|---|---:|---|---:|---:|---:|---:|
| test | 30 | 18 / 10 / 2 | 18/30 | 30/30 | 30/30 | 0.789 |
| each test language | 10 | see note | 6/10 | 10/10 | 10/10 | see note |
| dev | 6 | 5 / 1 / 0 | 5/6 | 6/6 | 6/6 | 0.917 |

Note: the number of three-document questions differs by language, so the MRR ceiling differs too.
These numbers must be recomputed after the drafts are edited and printed next to the results.

## Known weakness: credit is per document

A hit is given when any chunk of an acceptable document is retrieved, even if the needed sentence is
in a different chunk of that document. Documents are expected to split into about two or three chunks,
so retrieval scores can overstate what the answering model actually received.
