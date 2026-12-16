# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "sentence-transformers",
#   "rapidfuzz",
# ]
# ///
"""Automated similarity metrics for Lesson 09 translation evaluation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from rapidfuzz.distance import Levenshtein

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
_MODEL: Any = None


def _get_model() -> Any:
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        try:
            _MODEL = SentenceTransformer(MODEL_NAME, local_files_only=True)
        except Exception:
            _MODEL = SentenceTransformer(MODEL_NAME)
    return _MODEL


def levenshtein_sim(a: str, b: str) -> float:
    """Return 1 - edit_distance / max(len(a), len(b)), or 1.0 if both are empty."""
    max_len = max(len(a), len(b))
    if max_len == 0:
        return 1.0
    dist = Levenshtein.distance(a, b)
    return 1.0 - (dist / max_len)


def cosine_sim(a: str, b: str) -> float:
    """Return the dot product of L2-normalized embeddings for a and b."""
    model = _get_model()
    embeddings = model.encode([a, b], normalize_embeddings=True)
    return float(embeddings[0] @ embeddings[1])


def score_texts(a: str, b: str) -> dict[str, float]:
    """Compute Levenshtein similarity, cosine similarity, and cosine distance."""
    lev = levenshtein_sim(a, b)
    cos = cosine_sim(a, b)
    return {
        "levenshtein_sim": lev,
        "cosine_sim": cos,
        "cosine_dist": 1.0 - cos,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute Levenshtein and embedding cosine metrics for two UTF-8 files."
    )
    parser.add_argument("file_a", type=Path, help="First UTF-8 text file.")
    parser.add_argument("file_b", type=Path, help="Second UTF-8 text file.")
    args = parser.parse_args()

    text_a = args.file_a.read_text(encoding="utf-8").strip()
    text_b = args.file_b.read_text(encoding="utf-8").strip()
    scores = score_texts(text_a, text_b)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
