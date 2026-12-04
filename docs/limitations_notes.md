# Limitations to carry into the README

- The company, its terms and all documents are fictional. The test has 40 questions.
- The same author (Claude) wrote the corpus and drafted all questions. The Uzbek wording of the 13
  UZ test questions was rewritten by Claude and reviewed by the author, a native speaker
  (`eval/drafts/review_notes.md` marks which ones). The RU and EN questions were not independently
  written or reviewed by a native speaker.
- Claude models both answer and judge.
- The EN, RU and UZ question sets are different questions, so differences between languages are mixed
  with differences in difficulty.
- The corpus was expanded after the first question drafts existed (before any freeze, and before any
  retrieval code). Worked examples were written to avoid the question scenarios, but the author of
  the new text had seen the questions.
- The dev set has 10 questions, too few to separate close configurations.
- Retrieval credit is per document, not per passage (see `eval_metrics_draft.md`).
- After the first freeze (tag `pre-eval-freeze`), the T22 question was reworded once to remove an ambiguity (outer carton vs sealed hygiene bag); this happened before any retrieval or LLM code existed (tag `pre-eval-freeze-v2`).
