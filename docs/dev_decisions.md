# Decisions made on the dev set (Stage 2)

Everything here was decided using `eval/dev_questions.jsonl` only (6 answerable, 4 unanswerable).
No retrieval was run on the test set. Raw output: `results/dev_retrieval.json`.

## Fixed before any run (not tuned)

| setting | value |
|---|---|
| Chunking | `##` sections packed greedily up to 300 e5 tokens; long sections split at blank lines; no overlap; heading path at the top of each chunk |
| Chunks | 83 (max 300 tokens) |
| Embeddings | `intfloat/multilingual-e5-base` @ `d128750`, `query: ` / `passage: ` prefixes, normalised, cosine |
| Vector store | numpy matrix cached in `.cache/index` (no Chroma or other vector DB) |
| BM25 | own implementation, k1 = 1.2, b = 0.75, `\w+` casefolded tokens, no stemming or stop words |
| Fusion | RRF, k = 60, over the full dense ranking and the BM25 ranking |
| Configs | (b) **hybrid** = primary; (a) **dense** = ablation |
| Chunks per answer | k = 5 (no sweep; sweeps were cut) |

## Bug found on dev and fixed

The first dev run gave RRF rank credit to chunks with a BM25 score of 0. When no query word matches
the corpus, every BM25 score is 0, the stable sort keeps index order, and chunk 0 (`ACC-01#1`) was
ranked first for every RU and UZ question. Fix: chunks with BM25 score 0 are left out of the BM25
ranking. This is a correctness fix, not a tuned parameter, but it was found by looking at dev output.

## Dev retrieval results (after the fix)

Answerable dev questions only; 2 per language, so each language cell is 0, 0.5 or 1 question-level.

| config | lang | n | hit@1 | hit@3 | hit@5 | MRR@10 |
|---|---|---:|---:|---:|---:|---:|
| hybrid (b) | all | 6 | 0.33 | 0.67 | 0.67 | 0.47 |
| hybrid (b) | en | 2 | 0.50 | 1.00 | 1.00 | 0.75 |
| hybrid (b) | ru | 2 | 0.50 | 1.00 | 1.00 | 0.67 |
| hybrid (b) | uz | 2 | 0.00 | 0.00 | 0.00 | 0.00 |
| dense (a) | all | 6 | 0.33 | 0.67 | 0.67 | 0.44 |
| dense (a) | en | 2 | 0.50 | 1.00 | 1.00 | 0.67 |
| dense (a) | ru | 2 | 0.50 | 1.00 | 1.00 | 0.67 |
| dense (a) | uz | 2 | 0.00 | 0.00 | 0.00 | 0.00 |

Ceilings for dev: max hit@1 5/6, max hit@3 6/6, max MRR@10 0.917.

Observations:
- **BM25 does nothing for RU and UZ.** The corpus is English; RU and UZ questions match 0 chunks.
  For those questions hybrid = dense. Hybrid can only differ from dense on EN questions.
- **UZ retrieval failed on both dev questions.** D05 (kettle first use → PRD-01) and D06 (cash on
  delivery for the bed → PAY-03 + PRD-03) do not reach the top 10.
- `ACC-01#1` is a "hub" chunk: it appears in the dense top 5 for 7 of 10 dev questions.

## Refusal gate: decided, no score gate

The dev top-1 cosine does not separate answerable from unanswerable questions (answerable
0.782-0.868, unanswerable 0.759-0.815; the best rule-based threshold, 0.8168, would also refuse 3 of 6
answerable questions). **Decision (author): no retrieval-score gate.** Refusal is left to the
answering model and the refusal rubric. The new retrieval run (below) therefore computes no gate.
The threshold rule in `rag/metrics.py` (`choose_threshold`) is no longer used.

## Query translation (decided after the table above)

The table above shows UZ retrieval at 0/2 and BM25 matching nothing for RU/UZ. Decision: before
retrieval, the LLM (`claude-haiku-5-5`, `rag/translate.py`) rewrites **every** question, English
included, into a short English search query. Calls are cached (`.cache/llm/`) and token-logged
(`results/llm_log.jsonl`). Generation will still see the **original** question and answer in its language.

Configs (`results/dev_retrieval_translate.json`; `results/dev_retrieval.json` is kept unchanged):

| name | query | retrieval |
|---|---|---|
| (a) ablation | original question | dense |
| (b) **primary** | English query | hybrid BM25 + dense (RRF) |
| (c) diagnostic | English query | dense |

**Caveat: dev has only 2 answerable questions per language.** Every language cell is 0, 0.5 or 1,
and a one-question change moves it by 0.5. These numbers show direction only, not size.

| config | lang | n | hit@1 | hit@3 | hit@5 | MRR@10 |
|---|---|---:|---:|---:|---:|---:|
| (a) dense, original | all | 6 | 0.33 | 0.67 | 0.67 | 0.44 |
| (a) | en | 2 | 0.50 | 1.00 | 1.00 | 0.67 |
| (a) | ru | 2 | 0.50 | 1.00 | 1.00 | 0.67 |
| (a) | uz | 2 | 0.00 | 0.00 | 0.00 | 0.00 |
| (b) hybrid, translated | all | 6 | 0.67 | 0.83 | 0.83 | 0.75 |
| (b) | en | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| (b) | ru | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| (b) | uz | 2 | 0.00 | 0.50 | 0.50 | 0.25 |
| (c) dense, translated | all | 6 | 0.67 | 0.83 | 0.83 | 0.75 |
| (c) | en | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| (c) | ru | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| (c) | uz | 2 | 0.00 | 0.50 | 0.50 | 0.25 |

Ceilings for dev: max hit@1 5/6, max hit@3 6/6, max MRR@10 0.917.

Reading:
- Translation is what helps: (a) to (c) is +0.33 hit@1 and +0.31 MRR@10, with identical retrieval
  machinery. EN and RU reach hit@1 = 1.0 (the EN gain is the rewrite making the query shorter).
- **BM25 adds nothing on dev**: (b) and (c) have the same scores. With 2 questions per language
  this cannot show that hybrid is better or worse; it is the pre-set primary config, not a dev winner.
- UZ is still weak. D06 (cash on delivery for the bed) is found at hit@3. D05 (kettle first use) is
  not in the top 5 in either translated config: the model translated the Uzbek word as "teapot", not "kettle".
- The translation step is the new failure point for UZ; the UZ query is only as good as the rewrite.

### Translation prompt: found on dev, not fixed further

- Run 1 (`results/dev_retrieval_translate_prompt1.json`, kept): the model sometimes wrapped the query in
  chat text for UZ (`Question (Uzbek): ...`, `Translation: ...`, `Query: ...`). Scores were (b) hit@1 0.67 /
  MRR 0.75, (c) hit@1 0.67 / MRR 0.69.
- Run 2 (the table above): prompt asks for one bare line, question in `<question>` tags, code rejects
  multi-line output. This fixed D05 and D10, but **D06 still returns a rambling one-line output**
  (`Uzbek: "Can I pay cash when the wardrobe is delivered..." (karavot = bed, not wardrobe)...`), cut off at
  `max_tokens` 60. It is not a clean query. Not iterated further, to avoid tuning the prompt on 2 UZ questions.
  The same defect will affect the test set unless it is handled; the author decides how
  (stricter validation + retry, a different prompt, or accept and report it).
- The prompt changed between run 1 and run 2 because of what dev output showed. That is dev-set tuning
  of the prompt, on the same 10 questions the table reports.

## Translation safeguard (author decision, generic; not tuned to dev answers)

The prompt is **unchanged**. `rag/translate.py` now validates each output: one line, at most 25 words,
no label prefix (`Uzbek:`, `Translation:`, `Query:`, `Question (...):` and similar). If validation
fails, the identical request is sent once more (its own cache slot, so reruns are reproducible). If the
second output also fails, **retrieval uses the ORIGINAL question** and the record carries
`translation_fallback: true` (per question and in the translation log). Nothing else changes.

New results file: `results/dev_retrieval_translate_safeguard.json` (earlier files are kept).

| dev question | outcome |
|---|---|
| 9 of 10 | valid on the first attempt |
| D06 (UZ) | both attempts rejected (1st: `Uzbek: "...wardrobe..."` label, over 25 words; 2nd: two lines) -> **fallback to the original UZ question** |

Retrieval scores are identical to the run 2 table above (the D06 fallback query ranks the same as the
earlier garbled query did: hit@3 for D06 is not reached, UZ (b) hit@1 0.00, hit@3 0.50, MRR@10 0.25).
Translation fallbacks on dev: **1 of 10**.

### Known limitation: mistranslation

Validation checks the *form* of the query, not whether it is *right*. Examples seen on dev: the UZ
`karavot` (bed) was rendered as "wardrobe" in the rejected D06 output, and the UZ `choynak` (kettle) as
"teapot" in D05 (accepted, since it is a clean single line). These errors pass the safeguard. UZ retrieval
stays dependent on the single translation step; the effect is reported in the UZ rows and is not corrected.

## Generation + judge dry run on dev (Stage 3 preparation)

`tools/run_generation.py --split dev` (config b), `results/dev_generation_b.json`; prompts are in
`docs/eval_protocol.md`. First run found three format bugs, fixed without changing any prompt text:
(1) `max_tokens` 600 gave **empty** generator text for D04 and D06 (hidden reasoning used the budget) -> 2000;
(2) D08's judge reply was malformed JSON -> judge `max_tokens` 1000 and one retry on invalid output;
(3) the same one-retry rule for the generator. After the fix: 10/10 scored, no retries needed.
Result: 5/6 answerable correct (D06 incorrect: the PRD-03 chunk was not retrieved after the UZ
translation fallback, so the model said cash on delivery is possible), 4/4 correct refusals, no format
errors. Dev cost $0.0054 for the 10 questions (about $0.0005 each). These numbers are a smoke test, n is too small for conclusions.

## Cost

As of 2026-12-06: 21 successful calls (1 smoke test, 10 translations in run 1, 10 in run 2), 3,362 input and 450 output tokens, about **$0.0006** at Haiku 5.5 prices ($0.10 / $0.50 per million). The 2 failed smoke tests used 0 tokens.
