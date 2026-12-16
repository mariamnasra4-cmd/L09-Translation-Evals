# Lesson 09: Multilingual Translation Loop & Evaluation (`L09`)

This repository implements and evaluates a blind round-trip translation pipeline (**English → French → Hebrew → English**) in the **technology management** domain using isolated Google Antigravity CLI (`agy`) project agents, synthetic input noise, automated similarity metrics, an independent LLM judge, blind human calibration, and a paired permutation A/B test.

---

## 1. Translation Loop Architecture

Each evaluation case runs four fresh, isolated Antigravity CLI calls with no shared conversation history:

1. **Optional Noise Injection (`noise.py`, `seed = 42`):** Applied **only before the English → French step** across five conditions (`none 0%`, `char 20%`, `char 40%`, `word 20%`, `word 40%`) on four 85–87 word fictitious texts ([texts/t1.txt](texts/t1.txt)–[texts/t4.txt](texts/t4.txt)).
2. **English → French (`translator-fr`):** Receives only the Version A/B instruction and the English input.
3. **French → Hebrew (`translator-he`):** Receives only the French output from Step 2.
4. **Hebrew → English (`translator-en`):** Receives only the Hebrew output from Step 3.
5. **Independent Blind Judging (`judge` + `judge_tools.py`):** Receives only the clean original English, the final back-translated English, and measured `cosine_sim` (`paraphrase-multilingual-MiniLM-L12-v2`) and `levenshtein_sim` (`rapidfuzz`) scores—never the intermediate French/Hebrew texts.

### Fixed Models & Version A → B Change

- **Translator model (all 3 agents, Versions A & B):** `gemini-4-neon-high` (**Gemini 4 Neon (High)**).
- **Judge model (distinct model family):** `claude-sonnet-5-5-high` (**Claude Sonnet 5.5 (High)**), using the fixed rubric in [versions/judge.md](versions/judge.md).
- **Single prompt change in Version B:**
  - **Version A (`versions/A/`):** One-line direct instruction (`Translate the text you receive from X to Y. Output only the translation.`).
  - **Version B (`versions/B/`):** Adds a silent pre-translation/post-translation check instructing each translator to identify every person/organization name, number, date, and negation and verify all items are accurately preserved before outputting only the translation.

---

## 2. Reproducing Versions A and B (Antigravity + `uv`)

Prerequisites: Google Antigravity CLI (`agy`) signed in and `uv` installed. All Python scripts use PEP 723 inline dependency metadata, so `uv run` resolves dependencies automatically.

```bash
# 1. Verify project-level Antigravity agents are registered
agy agents

# 2. Run Version A (20 cases: 4 texts x 5 noise conditions, seed 42)
uv run run_loop.py --version A --workers 4

# 3. Generate the Version A noise robustness plot
uv run plot.py

# 4. Evaluate blind human labels against Judge and Cosine >= 0.85
uv run confusion.py

# 5. Run Version B with the same 20 cases, noise settings, models, and judge rubric
uv run run_loop.py --version B --workers 4

# 6. Run the one-sided paired permutation A/B test (10,000 sign flips, seed 0, alpha 0.05)
uv run ab_test.py
```

---

## 3. Observed Results Summary

For the full one-page synthesis, see [evals.md](evals.md).

- **Noise Robustness ([results/A.csv](results/A.csv), [results/B.csv](results/B.csv), [results/noise-A.png](results/noise-A.png)):** Translators recovered strongly from character noise via contextual spell-correction (Version A means: `none 0%` cosine `0.9525` / judge `4.25`; `char 20%` cosine `0.9542` / judge `4.25`; `char 40%` cosine `0.9480` / judge `3.75`), while unrelated word substitutions degraded every run to `judge_score = 1.00` and `0/4` meaning preserved (`word 20%` cosine `0.6151`; `word 40%` cosine `0.4393`).
- **Blind Calibration & Key False Positive ([results/human.csv](results/human.csv), [results/confusion.md](results/confusion.md), [results/confusion.png](results/confusion.png)):** Across 10 labeled Version A cases (`human_kept = yes` positive), both Judge (`meaning_preserved`) and Cosine (`>= 0.85`) achieved `5 TP, 1 FP, 0 FN, 4 TN` (`Accuracy = 0.900`, `Precision = 0.833`, `Recall = 1.000`). Both produced the same **False Positive on `t2-char-0.4`**, where 40% character noise corrupted *"Veridian Systems"* / *"Veridian"* into *"Meridian Systems"* / *"Meridian"*. Because the rest of the news passage stayed coherent, `cosine_sim` remained `0.8809` (`>= 0.85`) and the judge still returned `meaning_preserved = True` despite lowering `judge_score` to `2` (`names_ok = False`).
  - *Labeling disclosure:* **ChatGPT assisted in assigning the `human_kept` labels before the judge decisions were viewed**, preserving blindness to the judge outputs while introducing AI-assisted labeling rather than independent multi-human annotation.
- **Paired Permutation A/B Test ([results/ab.md](results/ab.md)):** Across `20` matched `(text, noise, level)` pairs (`H0`: Version B is not better than Version A; `10,000` random sign flips, `seed = 0`, `alpha = 0.05`):

| Metric | Mean A | Mean B | Mean Diff (B − A) | p-value | Effect Size ($d_z$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `judge_score` | 2.8500 | 2.8000 | -0.0500 | 0.8138 | -0.0980 |
| `cosine_sim` | 0.7818 | 0.7880 | +0.0062 | 0.1769 | 0.2173 |

  At $\alpha = 0.05$, we fail to reject $H_0$ for both `judge_score` ($p = 0.8138$) and `cosine_sim` ($p = 0.1769$): there is **no statistically significant evidence** that Version B outperforms Version A.
- **Resource Audit (10/90 Summary):** Across `160` logged calls (`60` baseline A product calls = `364,037` tokens / `37.4%`; `100` evaluation calls across A judging, B translations, and B judging = `608,880` tokens / `62.6%`; grand total `972,917` tokens, `3,475.25 s`), USD cost is marked **`unknown`** because `agy` does not report billing rates (full breakdown and retry-logging gap in [evals.md](evals.md)).

---

## 4. Checkpoint Screenshots & Visual Artifacts

### Stage 4 — Isolated Translator Calls & Same-Session Comparison ([runs/t1-loop.md](runs/t1-loop.md))

![Stage 4 isolated translator subagent calls](docs/screenshots/step04-subagent-calls.webp.png)
*Stage 4 isolated subagent execution (`translator-fr` → `translator-he` → `translator-en`) and shared wording/meaning shifts on `texts/t1.txt`.*

![Stage 4 blind vs same-session context comparison](docs/screenshots/step04-context-comparison.png.png)
*Stage 4 comparison showing five exact phrasing details restored by same-session context leakage vs. the blind back-translation.*

### Stage 6 — Levenshtein & Cosine Similarity Demo

![Stage 6 Levenshtein and cosine similarity demo](docs/screenshots/step06-similarity-metrics.png.png)
*Stage 6 metric demo: Levenshtein ranked inverted `R3` (`0.7595`) above faithful paraphrase `R1` (`0.7342`), while cosine similarity strongly favored `R1` (`0.9838` vs. `0.6845`).*

### Stage 7 — Independent Judge Demo (Additional Capture)

![Stage 7 independent judge JSON verdict](docs/screenshots/step07-judge-demo.webp.png)
*Stage 7 isolated `claude-sonnet-5-5-high` judge JSON verdict assigning `score = 1` to `R3` despite high Levenshtein similarity.*

### Stage 9 — Translation Quality vs. Noise Plot ([results/noise-A.png](results/noise-A.png))

![Stage 9 Version A translation quality vs noise plot screenshot](docs/screenshots/step09-noise-plot.png.png)
*Stage 9 plot screenshot showing Version A mean cosine similarity, mean Levenshtein similarity, and meaning-preserved fraction across character and word noise at 0%, 20%, and 40% (source chart: [results/noise-A.png](results/noise-A.png)).*

### Stage 10 — Confusion Matrices ([results/confusion.md](results/confusion.md), [results/confusion.png](results/confusion.png))

![Stage 10 confusion matrix CLI summary](docs/screenshots/step10-confusion-matrices.webp.png)
*Stage 10 confusion matrix summary (`Acc = 0.900`, `Prec = 0.833`, `Rec = 1.000`) and the `t2-char-0.4` (`Veridian` → `Meridian`) false-positive breakdown.*

![Stage 10 confusion matrix heatmaps](results/confusion.png)
*Generated 2×2 confusion matrices comparing Judge (`meaning_preserved`) and Cosine (`>= 0.85`) against the 10 labeled cases.*

### Stage 11 — Paired A/B Permutation Test ([results/ab.md](results/ab.md))

![Stage 11 paired permutation A/B test output](docs/screenshots/step11-ab-test.webp.png)
*Stage 11 paired permutation test (`n = 20`, `H0`, `p = 0.8138` for `judge_score`, `p = 0.1769` for `cosine_sim`) failing to reject `H0` at `alpha = 0.05`.*

---

## 5. Key Project Files

- **Evaluation summary:** [evals.md](evals.md)
- **Stage 4 blind vs. same-session run:** [runs/t1-loop.md](runs/t1-loop.md)
- **Metrics & results:** [results/A.csv](results/A.csv), [results/B.csv](results/B.csv), [results/noise-A.png](results/noise-A.png), [results/human.csv](results/human.csv), [results/confusion.md](results/confusion.md), [results/confusion.png](results/confusion.png), [results/ab.md](results/ab.md)
- **Core scripts:** `noise.py`, `judge_tools.py`, `run_loop.py`, `agy_runner.py`, `loop_io.py`, `plot.py`, `confusion.py`, `ab_test.py`
