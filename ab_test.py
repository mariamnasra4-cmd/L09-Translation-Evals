"""Stage 11: Paired permutation A/B test comparing Version A and Version B."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import random
from statistics import mean, stdev
from typing import Any

ALPHA = 0.05
N_PERMUTATIONS = 10_000
SEED = 0


def load_keyed_csv(path: Path) -> dict[tuple[str, str, float], dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    keyed: dict[tuple[str, str, float], dict[str, str]] = {}
    for row in rows:
        key = (row["text"].strip(), row["noise"].strip(), float(row["level"]))
        keyed[key] = row
    return keyed


def paired_permutation_test(
    a_vals: list[float],
    b_vals: list[float],
    n_perm: int = N_PERMUTATIONS,
    seed: int = SEED,
) -> dict[str, Any]:
    """One-sided paired sign-flip permutation test for H0: B is not better than A."""
    diffs = [b - a for a, b in zip(a_vals, b_vals)]
    n = len(diffs)
    if n == 0:
        raise ValueError("Cannot run permutation test with zero matched pairs.")

    mean_a = mean(a_vals)
    mean_b = mean(b_vals)
    obs_diff = mean(diffs)

    if n < 2:
        effect_size: str = "N/A"
    else:
        sd = stdev(diffs)
        effect_size = "N/A" if sd == 0.0 else f"{obs_diff / sd:.4f}"

    rng = random.Random(seed)
    exceed = 0
    tol = 1e-12
    for _ in range(n_perm):
        perm_mean = sum(d if rng.random() < 0.5 else -d for d in diffs) / n
        if perm_mean >= obs_diff - tol:
            exceed += 1
    p_value = (exceed + 1) / (n_perm + 1)

    return {
        "mean_a": mean_a,
        "mean_b": mean_b,
        "mean_diff": obs_diff,
        "p_value": p_value,
        "effect_size": effect_size,
    }


def build_conclusion(judge_res: dict[str, Any], cos_res: dict[str, Any], alpha: float = ALPHA) -> str:
    j_sig = judge_res["p_value"] < alpha and judge_res["mean_diff"] > 0
    c_sig = cos_res["p_value"] < alpha and cos_res["mean_diff"] > 0
    if j_sig and c_sig:
        return (
            f"At alpha = {alpha}, we reject H0 for both judge_score (p = {judge_res['p_value']:.4f}) "
            f"and cosine_sim (p = {cos_res['p_value']:.4f}), providing statistically significant evidence "
            "that Version B outperforms Version A."
        )
    if j_sig or c_sig:
        sig_name = "judge_score" if j_sig else "cosine_sim"
        ns_name = "cosine_sim" if j_sig else "judge_score"
        sig_p = judge_res["p_value"] if j_sig else cos_res["p_value"]
        ns_p = cos_res["p_value"] if j_sig else judge_res["p_value"]
        return (
            f"At alpha = {alpha}, we reject H0 for {sig_name} (p = {sig_p:.4f}) "
            f"but fail to reject H0 for {ns_name} (p = {ns_p:.4f}), giving mixed evidence "
            "of improvement for Version B over Version A."
        )
    return (
        f"At alpha = {alpha}, we fail to reject H0 for both judge_score (p = {judge_res['p_value']:.4f}) "
        f"and cosine_sim (p = {cos_res['p_value']:.4f}), so there is no statistically significant evidence "
        "that Version B outperforms Version A."
    )


def format_key(key: tuple[str, str, float]) -> str:
    lvl = "0" if key[2] == 0.0 else f"{key[2]:g}"
    return f"({key[0]}, {key[1]}, {lvl})"


def main() -> None:
    parser = argparse.ArgumentParser(description="Paired permutation A/B test on results/A.csv vs B.csv.")
    parser.add_argument("--a", dest="path_a", type=Path, default=Path("results/A.csv"))
    parser.add_argument("--b", dest="path_b", type=Path, default=Path("results/B.csv"))
    parser.add_argument("--out", type=Path, default=Path("results/ab.md"))
    args = parser.parse_args()

    a_map = load_keyed_csv(args.path_a)
    b_map = load_keyed_csv(args.path_b)
    matched_keys = sorted(a_map.keys() & b_map.keys())
    only_a = sorted(a_map.keys() - b_map.keys())
    only_b = sorted(b_map.keys() - a_map.keys())

    judge_res = paired_permutation_test(
        [float(a_map[k]["judge_score"]) for k in matched_keys],
        [float(b_map[k]["judge_score"]) for k in matched_keys],
    )
    cos_res = paired_permutation_test(
        [float(a_map[k]["cosine_sim"]) for k in matched_keys],
        [float(b_map[k]["cosine_sim"]) for k in matched_keys],
    )
    conclusion = build_conclusion(judge_res, cos_res, ALPHA)

    missing_summary = "None"
    if only_a or only_b:
        parts = []
        if only_a:
            parts.append("missing in B: " + ", ".join(format_key(k) for k in only_a))
        if only_b:
            parts.append("missing in A: " + ", ".join(format_key(k) for k in only_b))
        missing_summary = "; ".join(parts)

    md_lines = [
        "# Stage 11: Paired Permutation A/B Test (Version A vs. Version B)",
        "",
        f"- **Null hypothesis (H0):** Version B is not better than Version A (one-sided paired permutation test, {N_PERMUTATIONS:,} random sign flips, `seed = {SEED}`, `alpha = {ALPHA}`).",
        f"- **Matched pairs by `(text, noise, level)`:** {len(matched_keys)}",
        f"- **Missing cases:** {missing_summary}",
        "",
        "## Results",
        "",
        "| Metric | Mean A | Mean B | Mean Diff (B - A) | p-value | Effect Size (d_z) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
        f"| `judge_score` | {judge_res['mean_a']:.4f} | {judge_res['mean_b']:.4f} | {judge_res['mean_diff']:+.4f} | {judge_res['p_value']:.4f} | {judge_res['effect_size']} |",
        f"| `cosine_sim` | {cos_res['mean_a']:.4f} | {cos_res['mean_b']:.4f} | {cos_res['mean_diff']:+.4f} | {cos_res['p_value']:.4f} | {cos_res['effect_size']} |",
        "",
        "## Conclusion",
        "",
        conclusion,
        "",
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(md_lines), encoding="utf-8")

    print(f"Matched pairs: {len(matched_keys)} | Missing cases: {missing_summary}")
    print(f"H0: Version B is not better than Version A (one-sided, {N_PERMUTATIONS:,} sign flips, seed={SEED}, alpha={ALPHA})")
    print("-" * 82)
    print(f"{'Metric':<14} {'Mean A':>10} {'Mean B':>10} {'Diff (B-A)':>12} {'p-value':>10} {'Effect (d_z)':>14}")
    print("-" * 82)
    for name, res in (("judge_score", judge_res), ("cosine_sim", cos_res)):
        print(
            f"{name:<14} {res['mean_a']:>10.4f} {res['mean_b']:>10.4f} "
            f"{res['mean_diff']:>+12.4f} {res['p_value']:>10.4f} {res['effect_size']:>14}"
        )
    print("-" * 82)
    print(f"Conclusion: {conclusion}")
    print(f"Saved: {args.out}")


if __name__ == "__main__":
    main()
