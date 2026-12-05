# LLM choice

Checked on 2026-12-04 at:
- https://platform.claude.com/docs/en/about-claude/models/overview
- https://platform.claude.com/docs/en/about-claude/pricing

(The docs.claude.com URLs redirect to platform.claude.com.)

## Model

| | value |
|---|---|
| Model | Claude Haiku 5.5 |
| API model ID | `claude-haiku-5-5` (the alias is the same string) |
| Context window | 1M tokens |
| Max output | 128K tokens (synchronous Messages API) |

## Price (USD per million tokens)

| prompt length | input | output | batch input | batch output | cache read |
|---|---:|---:|---:|---:|---:|
| up to 100,000 tokens | 0.10 | 0.50 | 0.05 | 0.25 | 0.01 |
| over 100,000 tokens | 0.50 | 2.50 | 0.25 | 1.25 | 0.05 |

Every prompt in this project is far below 100,000 tokens, so the first row applies.

For reference: Sonnet 5.5 (`claude-sonnet-5-5`) costs $2 / $10 and Opus 5.5 (`claude-opus-5-5`)
costs $4 / $20.

Whether Haiku 5.5 is used for answering only, or also for judging, is fixed in
`docs/eval_protocol.md` (Stage 3).

## API notes (2026-12-06)

- `GET /v1/models` with the project key lists `claude-haiku-5-5`: the model ID above is correct.
- `temperature` is rejected by `claude-haiku-5-5`: HTTP 400 `invalid_request_error`,
  "`temperature` is deprecated for this model." The first smoke test (400, no message kept) and the
  retry that showed this message are both in `results/llm_log.jsonl`.
  `rag/llm.py` therefore sends **no temperature** (model default). Outputs are not guaranteed
  deterministic; the on-disk cache makes repeated runs reproducible.
