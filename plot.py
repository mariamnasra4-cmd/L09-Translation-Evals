# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib",
# ]
# ///
"""Plot translation robustness under character and word noise from results/<V>.csv."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

LEVELS = (0.0, 0.2, 0.4)
LEVEL_LABELS = ("0%", "20%", "40%")


def _parse_bool(val: str) -> float:
    return 1.0 if str(val).strip().lower() == "true" else 0.0


def load_rows(csv_path: Path) -> list[dict[str, str]]:
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def aggregate_series(rows: list[dict[str, str]], noise_type: str) -> dict[str, list[float]]:
    cos_vals: list[float] = []
    lev_vals: list[float] = []
    kept_vals: list[float] = []
    for lvl in LEVELS:
        if lvl == 0.0:
            subset = [r for r in rows if r["noise"] == "none" and float(r["level"]) == 0.0]
        else:
            subset = [r for r in rows if r["noise"] == noise_type and abs(float(r["level"]) - lvl) < 1e-9]
        if not subset:
            raise ValueError(f"Missing rows for noise={noise_type}, level={lvl}")
        cos_vals.append(mean(float(r["cosine_sim"]) for r in subset))
        lev_vals.append(mean(float(r["levenshtein_sim"]) for r in subset))
        kept_vals.append(mean(_parse_bool(r["meaning_preserved"]) for r in subset))
    return {"cosine": cos_vals, "levenshtein": lev_vals, "kept": kept_vals}


def make_plot(csv_path: Path, out_path: Path, title: str) -> None:
    rows = load_rows(csv_path)
    char_s = aggregate_series(rows, "char")
    word_s = aggregate_series(rows, "word")

    x = [0, 20, 40]
    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=150)

    # Character noise (solid lines, circle markers)
    ax.plot(x, char_s["cosine"], color="#1f77b4", linestyle="-", marker="o", linewidth=2.2, label="Cosine similarity (char noise)")
    ax.plot(x, char_s["levenshtein"], color="#ff7f0e", linestyle="-", marker="o", linewidth=2.2, label="Levenshtein similarity (char noise)")
    ax.plot(x, char_s["kept"], color="#2ca02c", linestyle="-", marker="o", linewidth=2.2, label="Meaning preserved fraction (char noise)")

    # Word noise (dashed lines, square markers; shares 0% no-noise baseline)
    ax.plot(x, word_s["cosine"], color="#1f77b4", linestyle="--", marker="s", linewidth=2.2, label="Cosine similarity (word noise)")
    ax.plot(x, word_s["levenshtein"], color="#ff7f0e", linestyle="--", marker="s", linewidth=2.2, label="Levenshtein similarity (word noise)")
    ax.plot(x, word_s["kept"], color="#2ca02c", linestyle="--", marker="s", linewidth=2.2, label="Meaning preserved fraction (word noise)")

    ax.set_title(title, fontsize=13, pad=12)
    ax.set_xlabel("Noise Level (%)", fontsize=11)
    ax.set_ylabel("Score / Fraction (0–1 scale)", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels(LEVEL_LABELS)
    ax.set_ylim(-0.02, 1.05)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=True, fontsize=9.5)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate noise robustness plot from results CSV.")
    parser.add_argument("--input", type=Path, default=Path("results/A.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/noise-A.png"))
    parser.add_argument("--title", default="Version A: Translation Quality vs. Input Noise (Char vs. Word)")
    args = parser.parse_args()
    make_plot(args.input, args.output, args.title)


if __name__ == "__main__":
    main()
