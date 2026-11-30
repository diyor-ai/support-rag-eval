# Limitations to carry into the README

- The company, its terms and all documents are fictional. The test has 40 questions.
- The same author (Claude) wrote the corpus and the question drafts. The human author edits or
  rewrites part of the questions; `eval/drafts/review_notes.md` records which ones.
- Claude models both answer and judge.
- The EN, RU and UZ question sets are different questions, so differences between languages are mixed
  with differences in difficulty.
- The corpus was expanded after the first question drafts existed (before any freeze, and before any
  retrieval code). Worked examples were written to avoid the question scenarios, but the author of
  the new text had seen the questions.
- The dev set has 10 questions, too few to separate close configurations.
- Retrieval credit is per document, not per passage (see `eval_metrics_draft.md`).
