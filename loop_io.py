"""Prompt loading and atomic JSONL/CSV persistence for Lesson 09 loops."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

TEXT_IDS = ("t1", "t2", "t3", "t4")
CONDITIONS: tuple[tuple[str, float], ...] = (
    ("none", 0.0),
    ("char", 0.2),
    ("char", 0.4),
    ("word", 0.2),
    ("word", 0.4),
)
CSV_FIELDS = (
    "id", "text", "noise", "level", "cosine_sim", "levenshtein_sim",
    "judge_score", "meaning_preserved", "input_tokens", "output_tokens",
    "cost_usd", "seconds",
)


def case_id(text_id: str, noise_type: str, level: float) -> str:
    level_str = "0" if level == 0.0 else f"{level:g}"
    return f"{text_id}-{noise_type}-{level_str}"


def build_cases(only: str | None) -> list[tuple[str, str, str, float]]:
    cases = [(case_id(t, n, lvl), t, n, lvl) for t in TEXT_IDS for n, lvl in CONDITIONS]
    return [c for c in cases if c[0] == only] if only else cases


def load_prompts(version: str) -> dict[str, str]:
    base = Path("versions") / version
    return {
        "fr": (base / "translator-fr.md").read_text(encoding="utf-8").strip(),
        "he": (base / "translator-he.md").read_text(encoding="utf-8").strip(),
        "en": (base / "translator-en.md").read_text(encoding="utf-8").strip(),
        "judge": (Path("versions") / "judge.md").read_text(encoding="utf-8").strip(),
    }


def load_existing(log_path: Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    if not log_path.exists():
        return records
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            records[rec["id"]] = rec
    return records


def persist_outputs(log_path: Path, csv_path: Path, records: dict[str, dict[str, Any]]) -> None:
    order = [case_id(t, n, lvl) for t in TEXT_IDS for n, lvl in CONDITIONS]
    ordered = [records[cid] for cid in order if cid in records]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in ordered) + "\n",
        encoding="utf-8",
    )
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for r in ordered:
            writer.writerow({
                "id": r["id"],
                "text": r["text"],
                "noise": r["noise"],
                "level": r["level"],
                "cosine_sim": r["metrics"]["cosine_sim"],
                "levenshtein_sim": r["metrics"]["levenshtein_sim"],
                "judge_score": r["judge"]["score"],
                "meaning_preserved": r["judge"]["meaning_preserved"],
                "input_tokens": r["totals"]["input_tokens"],
                "output_tokens": r["totals"]["output_tokens"],
                "cost_usd": r["totals"]["cost_usd"],
                "seconds": r["totals"]["seconds"],
            })
