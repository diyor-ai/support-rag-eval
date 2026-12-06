"""Minimal Anthropic Messages API client (stdlib only) with an on-disk cache and token log.

Every LLM call in the project goes through `call()`. Identical requests (model, system,
messages, max_tokens; no temperature, see docs/llm_choice.md) are served from `.cache/llm/` and cost nothing. Every
call, cached or not, is appended to `results/llm_log.jsonl` with token counts.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache" / "llm"
LOG_PATH = ROOT / "results" / "llm_log.jsonl"
MODEL = "claude-haiku-5-5"  # docs/llm_choice.md
URL = "https://api.anthropic.com/v1/messages"


def api_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "ANTHROPIC_API_KEY":
                key = value.strip().strip("'\"")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not found in environment or .env")
    return key


def call(messages: list[dict], system: str = "", max_tokens: int = 256,
         model: str = MODEL, purpose: str = "", use_cache: bool = True, slot: int = 0) -> dict:
    """Returns {"text", "input_tokens", "output_tokens", "cached", "status"}."""
    body = {"model": model, "max_tokens": max_tokens,
            "messages": messages}
    if system:
        body["system"] = system
    # `slot` > 0 gives a retry of an identical request its own cache entry (slot 0 keys are unchanged).
    keyed = body if slot == 0 else {**body, "_slot": slot}
    key = hashlib.sha256(json.dumps(keyed, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    path = CACHE_DIR / f"{key}.json"
    if use_cache and path.is_file():
        result = {**json.loads(path.read_text(encoding="utf-8")), "cached": True}
    else:
        result = _post(body)
        if result["status"] == 200:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        result["cached"] = False
    LOG_PATH.parent.mkdir(exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "purpose": purpose,
                            "model": model, "cached": result["cached"], "status": result["status"],
                            "latency_s": result.get("latency_s"),
                            "input_tokens": result["input_tokens"],
                            "output_tokens": result["output_tokens"],
                            **({"error": result.get("error"),
                                "error_message": result.get("error_message", "")}
                               if result["status"] != 200 else {})}) + "\n")
    return result


def _post(body: dict) -> dict:
    t0 = time.perf_counter()
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(), method="POST",
        headers={"x-api-key": api_key(), "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status, data = resp.status, json.load(resp)
    except urllib.error.HTTPError as e:
        status, data = e.code, {}
        err = e.read().decode("utf-8", "replace")
        try:
            data = json.loads(err)
        except ValueError:
            pass
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    usage = data.get("usage", {})
    out = {"status": status, "latency_s": round(time.perf_counter() - t0, 3), "text": text, "input_tokens": usage.get("input_tokens", 0),
           "output_tokens": usage.get("output_tokens", 0)}
    if status != 200:
        err_obj = data.get("error") or {}
        out["error"] = err_obj.get("type", "unknown")
        out["error_message"] = err_obj.get("message", "")
    return out
