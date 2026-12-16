"""Isolated Antigravity CLI invocation and judge JSON validation helpers."""

from __future__ import annotations

import json
import subprocess
import time
from typing import Any

TRANSLATOR_MODEL = "gemini-4-neon-high"
JUDGE_MODEL = "claude-sonnet-5-5-high"

REQUIRED_JUDGE_FIELDS: dict[str, type | tuple[type, ...]] = {
    "score": int,
    "meaning_preserved": bool,
    "names_ok": bool,
    "numbers_ok": bool,
    "negation_ok": bool,
    "invented": bool,
    "cosine_sim": (int, float),
    "levenshtein_sim": (int, float),
    "reason": str,
}


def run_agy_call(
    agent: str,
    model: str,
    prompt: str,
    timeout_sec: int = 180,
) -> dict[str, Any]:
    """Run one fresh isolated agy CLI turn and return response plus audit metadata."""
    cmd = [
        "agy",
        "--agent",
        agent,
        "--model",
        model,
        "--mode",
        "auto",
        "--sandbox",
        "--disable-slash-commands",
        "--output-format",
        "json",
        "--print-timeout",
        f"{timeout_sec}s",
        "-p",
        prompt,
    ]
    start = time.monotonic()
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_sec + 30,
    )
    wall_seconds = round(time.monotonic() - start, 3)

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"agy failed for {agent} ({model}): exit {proc.returncode}: {err[:400]}")

    payload = _parse_json_object(proc.stdout)
    status = payload.get("status", "UNKNOWN")
    if status != "SUCCESS":
        raise RuntimeError(f"agy non-success for {agent}: status={status}, raw={proc.stdout[:400]}")

    response = str(payload.get("response", "")).strip()
    if not response:
        raise RuntimeError(f"Empty response from {agent} ({model})")

    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    in_tok = usage.get("input_tokens")
    out_tok = usage.get("output_tokens")
    duration = payload.get("duration_seconds")

    return {
        "agent": agent,
        "model": model,
        "conversation_id": payload.get("conversation_id", "unknown"),
        "status": status,
        "response": response,
        "input_tokens": int(in_tok) if isinstance(in_tok, int) else "unknown",
        "output_tokens": int(out_tok) if isinstance(out_tok, int) else "unknown",
        "thinking_tokens": int(usage["thinking_tokens"]) if isinstance(usage.get("thinking_tokens"), int) else "unknown",
        "cache_read_tokens": int(usage["cache_read_tokens"]) if isinstance(usage.get("cache_read_tokens"), int) else "unknown",
        "cost_usd": "unknown",
        "seconds": round(float(duration), 3) if isinstance(duration, (int, float)) else wall_seconds,
        "wall_seconds": wall_seconds,
    }


def _parse_json_object(raw: str) -> dict[str, Any]:
    """Extract a JSON object from CLI output, tolerating surrounding noise lines."""
    text = raw.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in reversed(lines):
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        obj = json.loads(text[start : end + 1])
        if isinstance(obj, dict):
            return obj
    raise ValueError(f"Could not parse JSON object from output: {text[:300]}")


def parse_judge_verdict(raw_response: str) -> dict[str, Any]:
    """Parse and strictly validate the judge's JSON verdict."""
    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        cleaned = "\n".join(line for line in lines if not line.strip().startswith("```")).strip()

    verdict = _parse_json_object(cleaned)
    for field, expected in REQUIRED_JUDGE_FIELDS.items():
        if field not in verdict:
            raise ValueError(f"Judge JSON missing required field: {field}")
        val = verdict[field]
        if expected is int:
            if isinstance(val, bool) or not isinstance(val, int) or not (1 <= val <= 5):
                raise ValueError(f"Judge field {field} must be integer 1-5, got {val!r}")
        elif expected is bool:
            if not isinstance(val, bool):
                raise ValueError(f"Judge field {field} must be bool, got {val!r}")
        elif not isinstance(val, expected):
            raise ValueError(f"Judge field {field} has wrong type: {type(val).__name__}")
    verdict["reason"] = " ".join(str(verdict["reason"]).splitlines()).strip()
    return verdict


def sum_metric(calls: list[dict[str, Any]], key: str) -> int | float | str:
    """Sum a numeric metric across calls, returning 'unknown' if any value is unavailable."""
    values = [call.get(key) for call in calls]
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in values):
        return "unknown"
    total = sum(values)
    return round(total, 3) if isinstance(total, float) else total
