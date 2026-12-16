# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "sentence-transformers",
#   "rapidfuzz",
# ]
# ///
"""Stage 8 experiment runner: noisy EN->FR->HE->EN loop and blind judging."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import threading
from typing import Any

from agy_runner import (
    JUDGE_MODEL,
    TRANSLATOR_MODEL,
    parse_judge_verdict,
    run_agy_call,
    sum_metric,
)
import judge_tools
from loop_io import build_cases, load_existing, load_prompts, persist_outputs
import noise

SEED = 42
SCORE_LOCK = threading.Lock()
IO_LOCK = threading.Lock()


def apply_noise(text: str, noise_type: str, level: float) -> str:
    if noise_type == "none" or level == 0.0:
        return text
    if noise_type == "char":
        return noise.char_noise(text, level, SEED)
    return noise.word_noise(text, level, SEED)


def run_case(
    cid: str, version: str, text_id: str, noise_type: str, level: float, prompts: dict[str, str]
) -> dict[str, Any]:
    original_en = (Path("texts") / f"{text_id}.txt").read_text(encoding="utf-8").strip()
    input_en = apply_noise(original_en, noise_type, level)

    fr_call = run_agy_call("translator-fr", TRANSLATOR_MODEL, f"{prompts['fr']}\n\n{input_en}")
    he_call = run_agy_call("translator-he", TRANSLATOR_MODEL, f"{prompts['he']}\n\n{fr_call['response']}")
    en_call = run_agy_call("translator-en", TRANSLATOR_MODEL, f"{prompts['en']}\n\n{he_call['response']}")
    final_en = en_call["response"]

    with SCORE_LOCK:
        metrics = judge_tools.score_texts(original_en, final_en)

    judge_prompt = (
        f"{prompts['judge']}\n\n"
        "The original text, final English text, and measured judge_tools.py scores are provided below. "
        "Do not call tools or re-run judge_tools.py; use these exact measured scores and return ONLY valid JSON.\n\n"
        f"ORIGINAL:\n{original_en}\n\nFINAL:\n{final_en}\n\n"
        f"MEASURED_SCORES:\ncosine_sim={metrics['cosine_sim']}\nlevenshtein_sim={metrics['levenshtein_sim']}\n"
    )
    judge_call = run_agy_call("judge", JUDGE_MODEL, judge_prompt)
    verdict = parse_judge_verdict(judge_call["response"])
    verdict["cosine_sim"] = metrics["cosine_sim"]
    verdict["levenshtein_sim"] = metrics["levenshtein_sim"]

    calls = {
        "translator_fr": {k: v for k, v in fr_call.items() if k != "response"},
        "translator_he": {k: v for k, v in he_call.items() if k != "response"},
        "translator_en": {k: v for k, v in en_call.items() if k != "response"},
        "judge": {k: v for k, v in judge_call.items() if k != "response"},
    }
    call_list = list(calls.values())
    return {
        "id": cid, "version": version, "text": text_id, "noise": noise_type,
        "level": level, "seed": SEED, "original_en": original_en, "input_en": input_en,
        "french": fr_call["response"], "hebrew": he_call["response"], "final_en": final_en,
        "metrics": metrics, "judge": verdict, "calls": calls,
        "totals": {
            "input_tokens": sum_metric(call_list, "input_tokens"),
            "output_tokens": sum_metric(call_list, "output_tokens"),
            "cost_usd": "unknown",
            "seconds": sum_metric(call_list, "seconds"),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Lesson 09 translation evaluation loop.")
    parser.add_argument("--version", choices=("A", "B"), required=True)
    parser.add_argument("--only", default=None, help="Run only one case ID, e.g. t1-none-0.")
    parser.add_argument("--workers", type=int, default=4, help="Parallel loops (1-4).")
    args = parser.parse_args()
    workers = max(1, min(4, args.workers))

    prompts = load_prompts(args.version)
    log_path = Path("runs") / f"log-{args.version}.jsonl"
    csv_path = Path("results") / f"{args.version}.csv"
    records = load_existing(log_path)
    pending = [c for c in build_cases(args.only) if c[0] not in records]

    if pending:
        judge_tools._get_model()

    failed: list[tuple[str, str]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(run_case, cid, args.version, t, n, lvl, prompts): cid for cid, t, n, lvl in pending}
        for fut in as_completed(futs):
            cid = futs[fut]
            try:
                rec = fut.result()
                with IO_LOCK:
                    records[cid] = rec
                    persist_outputs(log_path, csv_path, records)
                print(f"[DONE] {cid}", flush=True)
            except Exception as exc:
                failed.append((cid, str(exc)))
                print(f"[FAIL] {cid}: {exc}", flush=True)

    print(f"Summary version={args.version}: completed={len(records)} failed={len(failed)}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
