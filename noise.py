"""Inject deterministic character-level or word-level noise into UTF-8 text."""

from __future__ import annotations

import argparse
from pathlib import Path
import random
import re
import sys

KEYBOARD_NEIGHBORS: dict[str, str] = {
    "q": "wa", "w": "qeas", "e": "wrds", "r": "etdf", "t": "ryfg",
    "y": "tugh", "u": "yihj", "i": "uojk", "o": "ipkl", "p": "ol",
    "a": "qwsz", "s": "awedxz", "d": "serfcx", "f": "drtgvc",
    "g": "ftyhbv", "h": "gyujnb", "j": "huikmn", "k": "jiolm", "l": "kop",
    "z": "asx", "x": "zsdc", "c": "xdfv", "v": "cfgb", "b": "vghn",
    "n": "bhjm", "m": "njk",
}

UNRELATED_WORDS: tuple[str, ...] = (
    "acorn", "anchor", "apricot", "banjo", "biscuit", "blanket", "bonsai",
    "bucket", "cactus", "candle", "canyon", "chimney", "cinnamon", "clover",
    "compass", "dolphin", "feather", "fiddle", "flannel", "glacier", "gravel",
    "hammock", "harbor", "hyena", "igloo", "jigsaw", "kettle", "koala",
    "lantern", "lizard", "mango", "marble", "meadow", "muffin", "mustard",
    "napkin", "noodle", "orchard", "otter", "oyster", "paddle", "peacock",
    "pebble", "pickle", "pretzel", "quartz", "quilt", "ribbon", "saffron",
    "sparrow", "teapot", "thimble", "tulip", "turnip", "umbrella", "velvet",
    "violin", "waffle", "walnut", "walrus",
)

TOKEN_RE = re.compile(r"[A-Za-z]+|[^A-Za-z]+")


def _validate_level(level: float) -> None:
    if not 0.0 <= level <= 1.0:
        raise ValueError(f"level must be between 0.0 and 1.0, got {level}")


def _match_case(word: str, template: str) -> str:
    if template.isupper() and len(template) > 1:
        return word.upper()
    if template[0].isupper():
        return word.capitalize()
    return word


def char_noise(text: str, level: float, seed: int) -> str:
    """Corrupt a fraction of letters via neighbor replacement, deletion, or adjacent swap."""
    _validate_level(level)
    if level == 0.0:
        return text

    rng = random.Random(seed)
    tokens = TOKEN_RE.findall(text)
    coords = [
        (tok_idx, char_idx)
        for tok_idx, tok in enumerate(tokens)
        if tok.isalpha()
        for char_idx in range(len(tok))
    ]
    count = round(len(coords) * level)
    selected = set(rng.sample(coords, count))

    result: list[str] = []
    for tok_idx, tok in enumerate(tokens):
        if not tok.isalpha():
            result.append(tok)
            continue
        chars = list(tok)
        out: list[str] = []
        i = 0
        while i < len(chars):
            if (tok_idx, i) not in selected:
                out.append(chars[i])
                i += 1
                continue
            ops = ["delete"]
            if chars[i].lower() in KEYBOARD_NEIGHBORS:
                ops.append("replace")
            if i + 1 < len(chars):
                ops.append("swap")
            op = rng.choice(ops)
            if op == "replace":
                neighbor = rng.choice(KEYBOARD_NEIGHBORS[chars[i].lower()])
                out.append(neighbor.upper() if chars[i].isupper() else neighbor)
                i += 1
            elif op == "swap":
                out.append(chars[i + 1])
                out.append(chars[i])
                i += 2
            else:
                i += 1
        result.append("".join(out))
    return "".join(result)


def word_noise(text: str, level: float, seed: int) -> str:
    """Replace a fraction of alphabetic words with unrelated English words."""
    _validate_level(level)
    if level == 0.0:
        return text

    rng = random.Random(seed)
    tokens = TOKEN_RE.findall(text)
    word_indices = [idx for idx, tok in enumerate(tokens) if tok.isalpha()]
    count = round(len(word_indices) * level)
    for idx in sorted(rng.sample(word_indices, count)):
        original = tokens[idx]
        replacement = rng.choice(UNRELATED_WORDS)
        while replacement == original.lower():
            replacement = rng.choice(UNRELATED_WORDS)
        tokens[idx] = _match_case(replacement, original)
    return "".join(tokens)


def main() -> None:
    parser = argparse.ArgumentParser(description="Inject character or word noise into text.")
    parser.add_argument("file", type=Path, help="Input UTF-8 text file.")
    parser.add_argument("--type", dest="noise_type", choices=("char", "word"), required=True)
    parser.add_argument("--level", type=float, required=True, help="Noise fraction in [0.0, 1.0].")
    parser.add_argument("--seed", type=int, default=42, help="Local RNG seed.")
    args = parser.parse_args()

    text = args.file.read_text(encoding="utf-8")
    fn = char_noise if args.noise_type == "char" else word_noise
    output = fn(text, args.level, args.seed)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(output)


if __name__ == "__main__":
    main()
