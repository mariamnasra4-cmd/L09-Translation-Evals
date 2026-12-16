# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib",
# ]
# ///
"""Stage 10: Validate blind human labels against Judge and Cosine >= 0.85."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _fmt_ratio(num: int, den: int) -> str:
    return "N/A" if den == 0 else f"{num / den:.3f}"


def _parse_bool(val: str) -> bool:
    return str(val).strip().lower() == "true"


def load_and_validate(human_path: Path, results_path: Path) -> list[dict[str, Any]]:
    with human_path.open("r", encoding="utf-8", newline="") as fh:
        human_rows = list(csv.DictReader(fh))
    with results_path.open("r", encoding="utf-8", newline="") as fh:
        a_by_id = {r["id"].strip(): r for r in csv.DictReader(fh)}

    if len(human_rows) != 10:
        raise ValueError(f"Expected 10 rows in {human_path}, found {len(human_rows)}")

    seen: set[str] = set()
    joined: list[dict[str, Any]] = []
    for idx, row in enumerate(human_rows, start=1):
        cid = (row.get("id") or "").strip()
        if not cid:
            raise ValueError(f"Row {idx} in {human_path} is missing an id")
        if cid in seen:
            raise ValueError(f"Duplicate id '{cid}' in {human_path}")
        seen.add(cid)

        label = (row.get("human_kept") or "").strip().lower()
        if label not in ("yes", "no"):
            raise ValueError(f"Invalid or missing human_kept label for '{cid}': {row.get('human_kept')!r}")
        if cid not in a_by_id:
            raise ValueError(f"Case id '{cid}' in {human_path} not found in {results_path}")

        a_row = a_by_id[cid]
        joined.append({
            "id": cid,
            "original": row["original"],
            "final": row["final"],
            "human_label": label,
            "human_pos": label == "yes",
            "judge_pos": _parse_bool(a_row["meaning_preserved"]),
            "judge_score": int(a_row["judge_score"]),
            "cosine_sim": float(a_row["cosine_sim"]),
            "levenshtein_sim": float(a_row["levenshtein_sim"]),
            "cosine_pos": float(a_row["cosine_sim"]) >= 0.85,
        })
    return joined


def evaluate_method(rows: list[dict[str, Any]], pred_key: str) -> dict[str, Any]:
    tp = fp = fn = tn = 0
    fps: list[dict[str, Any]] = []
    fns: list[dict[str, Any]] = []
    for r in rows:
        actual, pred = r["human_pos"], r[pred_key]
        if actual and pred:
            tp += 1
        elif not actual and pred:
            fp += 1
            fps.append(r)
        elif actual and not pred:
            fn += 1
            fns.append(r)
        else:
            tn += 1
    n = tp + fp + fn + tn
    return {
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "accuracy": _fmt_ratio(tp + tn, n),
        "precision": _fmt_ratio(tp, tp + fp),
        "recall": _fmt_ratio(tp, tp + fn),
        "fp_examples": fps,
        "fn_examples": fns,
    }


def _outcome(actual: bool, pred: bool) -> str:
    if actual and pred:
        return "TP"
    if not actual and pred:
        return "FP"
    if actual and not pred:
        return "FN"
    return "TN"


def save_plot(judge_m: dict[str, Any], cos_m: dict[str, Any], out_png: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), dpi=150)
    panels = [
        ("Judge (meaning_preserved)", judge_m),
        ("Cosine Rule (cosine_sim >= 0.85)", cos_m),
    ]
    for ax, (title, m) in zip(axes, panels):
        matrix = [[m["TP"], m["FN"]], [m["FP"], m["TN"]]]
        labels = [
            [f"TP\n{m['TP']}", f"FN\n{m['FN']}"],
            [f"FP\n{m['FP']}", f"TN\n{m['TN']}"],
        ]
        vmax = max(1, max(m["TP"], m["FP"], m["FN"], m["TN"]))
        ax.imshow(matrix, cmap="Blues", vmin=0, vmax=vmax)
        for i in range(2):
            for j in range(2):
                color = "white" if matrix[i][j] > vmax * 0.55 else "#111111"
                ax.text(j, i, labels[i][j], ha="center", va="center", fontsize=12, fontweight="bold", color=color)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["Pred: Positive", "Pred: Negative"])
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["Human: yes (+)", "Human: no (-)"])
        ax.set_title(title, fontsize=11, pad=10)
        ax.set_xlabel(f"Acc={m['accuracy']}  Prec={m['precision']}  Rec={m['recall']}", fontsize=9.5, labelpad=8)

    fig.suptitle("Stage 10 Confusion Matrices vs. Blind Human Labels (n=10)", fontsize=12.5, y=0.98)
    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, bbox_inches="tight")
    plt.close(fig)


def _format_example(kind: str, method_name: str, row: dict[str, Any]) -> str:
    return (
        f"- **{kind} example (`{row['id']}`, {method_name}):** "
        f"human_kept=`{row['human_label']}`, judge `meaning_preserved`=`{row['judge_pos']}` "
        f"(score `{row['judge_score']}`), `cosine_sim`=`{row['cosine_sim']:.4f}`, "
        f"`levenshtein_sim`=`{row['levenshtein_sim']:.4f}`.\n"
        f"  - *Original:* {row['original'][:180]}...\n"
        f"  - *Final:* {row['final'][:180]}..."
    )


def save_markdown(
    rows: list[dict[str, Any]],
    judge_m: dict[str, Any],
    cos_m: dict[str, Any],
    out_md: Path,
) -> None:
    lines = [
        "# Stage 10: Confusion Matrix Evaluation (Version A, n=10)",
        "",
        "Positive class: `human_kept = yes`.",
        "",
        "## Summary Metrics",
        "",
        "| Method | TP | FP | FN | TN | Accuracy | Precision | Recall |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        f"| Judge (`meaning_preserved`) | {judge_m['TP']} | {judge_m['FP']} | {judge_m['FN']} | {judge_m['TN']} | {judge_m['accuracy']} | {judge_m['precision']} | {judge_m['recall']} |",
        f"| Cosine (`cosine_sim >= 0.85`) | {cos_m['TP']} | {cos_m['FP']} | {cos_m['FN']} | {cos_m['TN']} | {cos_m['accuracy']} | {cos_m['precision']} | {cos_m['recall']} |",
        "",
        "## Per-Case Comparison",
        "",
        "| id | human_kept | judge_score | judge_kept | judge_outcome | cosine_sim | cos>=0.85 | cosine_outcome |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        lines.append(
            f"| `{r['id']}` | `{r['human_label']}` | {r['judge_score']} | `{r['judge_pos']}` | "
            f"`{_outcome(r['human_pos'], r['judge_pos'])}` | {r['cosine_sim']:.4f} | "
            f"`{r['cosine_pos']}` | `{_outcome(r['human_pos'], r['cosine_pos'])}` |"
        )

    lines.extend([
        "",
        "## FP and FN in Translation Evaluation",
        "",
        "- **False Positive (FP):** The evaluator marks a translation as meaning-preserving when a human judges that meaning was lost or corrupted (e.g., an entity name changed or subtle factual drift slipped past high embedding similarity). In production QA, FPs are risky because broken translations pass silently.",
        "- **False Negative (FN):** The evaluator flags a translation as failing to preserve meaning when a human judges it acceptable (e.g., valid paraphrasing or stylistic shifts penalized too harshly). In production QA, FNs create unnecessary review work or reject good outputs.",
        "",
        "## Observed Examples",
        "",
    ])

    fp_pair = (
        ("Judge (`meaning_preserved`)", judge_m["fp_examples"][0])
        if judge_m["fp_examples"]
        else (("Cosine (`>= 0.85`)", cos_m["fp_examples"][0]) if cos_m["fp_examples"] else None)
    )
    fn_pair = (
        ("Judge (`meaning_preserved`)", judge_m["fn_examples"][0])
        if judge_m["fn_examples"]
        else (("Cosine (`>= 0.85`)", cos_m["fn_examples"][0]) if cos_m["fn_examples"] else None)
    )

    lines.append(_format_example("FP", fp_pair[0], fp_pair[1]) if fp_pair else "- **FP example:** None observed for either method.")
    lines.append(_format_example("FN", fn_pair[0], fn_pair[1]) if fn_pair else "- **FN example:** None observed for either method.")
    lines.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Stage 10 confusion matrices.")
    parser.add_argument("--human", type=Path, default=Path("results/human.csv"))
    parser.add_argument("--results", type=Path, default=Path("results/A.csv"))
    parser.add_argument("--out-md", type=Path, default=Path("results/confusion.md"))
    parser.add_argument("--out-png", type=Path, default=Path("results/confusion.png"))
    args = parser.parse_args()

    rows = load_and_validate(args.human, args.results)
    judge_m = evaluate_method(rows, "judge_pos")
    cos_m = evaluate_method(rows, "cosine_pos")
    save_markdown(rows, judge_m, cos_m, args.out_md)
    save_plot(judge_m, cos_m, args.out_png)

    print("Stage 10 Confusion Matrix Summary (Positive: human_kept=yes, n=10)")
    print("-" * 78)
    print(f"{'Method':<30} {'TP':>3} {'FP':>3} {'FN':>3} {'TN':>3}  {'Acc':>6}  {'Prec':>6}  {'Rec':>6}")
    print("-" * 78)
    for label, m in (("Judge (meaning_preserved)", judge_m), ("Cosine (cosine_sim >= 0.85)", cos_m)):
        print(
            f"{label:<30} {m['TP']:>3} {m['FP']:>3} {m['FN']:>3} {m['TN']:>3}  "
            f"{m['accuracy']:>6}  {m['precision']:>6}  {m['recall']:>6}"
        )
    print("-" * 78)
    print(f"Saved: {args.out_md} and {args.out_png}")


if __name__ == "__main__":
    main()
