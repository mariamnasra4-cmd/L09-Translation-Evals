# Lesson 09 Evaluation Summary (`L09`)

## 1. Experimental Setup

- **Translation Loop:** Four isolated Antigravity CLI (`agy`) calls per case: `EN -> FR` (`translator-fr`), `FR -> HE` (`translator-he`), `HE -> EN` (`translator-en`), and blind QA (`judge`), paired with `judge_tools.py` (`paraphrase-multilingual-MiniLM-L12-v2` cosine similarity and `rapidfuzz` Levenshtein similarity). Each translator received only the preceding step's output; the judge received only the clean original, final English, and measured scores.
- **Fixed Models:** Translators ran on **Gemini 4 Neon (High)** (`gemini-4-neon-high`); the judge ran on **Claude Sonnet 5.5 (High)** (`claude-sonnet-5-5-high`).
- **Test Texts (Technology Management, 85–87 words, fictitious entities):** [t1.txt](texts/t1.txt) (academic abstract), [t2.txt](texts/t2.txt) (news item), [t3.txt](texts/t3.txt) (informal idiom-heavy paragraph), and [t4.txt](texts/t4.txt) (factual audit with two person names, numbers, a date, and two negations).
- **Noise Conditions (`seed = 42`, applied only before `EN -> FR`):** `none 0%`, `char 20%`, `char 40%`, `word 20%`, and `word 40%` (20 cases per version).
- **Single Prompt Change (`A -> B`):** Version A ([versions/A/](versions/A/translator-fr.md)) used a one-line direct translation prompt. Version B ([versions/B/](versions/B/translator-fr.md)) added one directive to silently identify and verify all names, numbers, dates, and negations while outputting only the translation. Models and [versions/judge.md](versions/judge.md) stayed fixed.

## 2. Observed Results

- **Noise Robustness ([results/A.csv](results/A.csv), [results/B.csv](results/B.csv), [results/noise-A.png](results/noise-A.png)):** Translators largely recovered from character noise (Version A means: `none 0%` cos `0.9525` / lev `0.7989` / judge `4.25`; `char 20%` cos `0.9542` / judge `4.25`; `char 40%` cos `0.9480` / judge `3.75`), whereas word noise collapsed every run to `judge_score = 1.00` and `0/4` meaning preserved (`word 20%` cos `0.6151`; `word 40%` cos `0.4393`).
- **Human Calibration ([results/confusion.md](results/confusion.md)):** On 10 blind-labeled Version A cases (`human_kept = yes` positive), both Judge (`meaning_preserved`) and Cosine (`>= 0.85`) scored `5 TP, 1 FP, 0 FN, 4 TN` (`Accuracy = 0.900`, `Precision = 0.833`, `Recall = 1.000`). Both produced the same **False Positive (`t2-char-0.4`)**, where 40% character noise turned *"Veridian Systems"* / *"Veridian"* into *"Meridian Systems"* / *"Meridian"*; `cosine_sim` stayed `0.8809` (`>= 0.85`) and the judge still returned `meaning_preserved = True` despite lowering `judge_score` to `2` (`names_ok = False`).
- **Paired A/B Test ([results/ab.md](results/ab.md)):** Across `20` matched `(text, noise, level)` pairs (`H0`: Version B is not better than Version A; one-sided permutation test, `10,000` sign flips, `seed = 0`, `alpha = 0.05`):

| Metric | Mean A | Mean B | Mean Diff (B − A) | p-value | Effect Size ($d_z$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `judge_score` | 2.8500 | 2.8000 | -0.0500 | 0.8138 | -0.0980 |
| `cosine_sim` | 0.7818 | 0.7880 | +0.0062 | 0.1769 | 0.2173 |

  *Conclusion:* At $\alpha = 0.05$, we fail to reject $H_0$ for both `judge_score` ($p = 0.8138$) and `cosine_sim` ($p = 0.1769$), providing no statistically significant evidence that Version B outperforms Version A.

## 3. Metric & Judge Limitations

- **Levenshtein similarity:** Penalizes valid paraphrasing while missing meaning inversions (Stage 6 ranked inverted `R3` at `0.7595` above faithful paraphrase `R1` at `0.7342`; clean Version A runs averaged only `0.7989`).
- **Cosine similarity:** Tracks broad topic overlap rather than local factual accuracy; on `t2-char-0.4`, corrupting *"Veridian"* to *"Meridian"* twice still yielded `0.8809 >= 0.85` (FP).
- **Model judge:** Structured fields can contradict each other; on `t2-char-0.4`, `claude-sonnet-5-5-high` flagged `names_ok = False` and `score = 2` yet still emitted `meaning_preserved = True`.

## 4. 10/90 Audit ([runs/log-A.jsonl](runs/log-A.jsonl), [runs/log-B.jsonl](runs/log-B.jsonl))

Each logged call is counted once (`160` unique `conversation_id`s). USD cost is `unknown` because `agy` reports tokens and seconds without billing rates.

| Category | Calls | Input Tokens | Output Tokens | Total Tokens | Share | Elapsed (s) | Cost (USD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Product:** Baseline A translations | 60 | 148,320 | 215,717 | 364,037 | 37.4% | 1,525.63 | unknown |
| **Eval:** A judging | 20 | 91,342 | 4,974 | 96,316 | 9.9% | 62.01 | unknown |
| **Eval:** B translations | 60 | 156,037 | 260,009 | 416,046 | 42.8% | 1,824.63 | unknown |
| **Eval:** B judging | 20 | 91,339 | 5,179 | 96,518 | 9.9% | 62.98 | unknown |
| **Eval subtotal** | **100** | **338,718** | **270,162** | **608,880** | **62.6%** | **1,949.62** | **unknown** |
| **Logged total** | **160** | **487,038** | **485,879** | **972,917** | **100.0%** | **3,475.25** | **unknown** |

Evaluation consumed **62.6%** of logged tokens and **62.5%** of calls (Version B added `+20.5%` translator output tokens without significant quality gain). **Retry-logging gap:** `run_loop.py` writes only completed cases to JSONL, so one failed `translator-fr` call on Version A `t4-char-0.4` (transient Gemini content-safety block, resolved on retry) and earlier Stage 4/7 calibration runs are omitted, slightly understating total evaluation overhead.

## 5. Limits & Next Step

- **Limits:** Small sample (**4 texts**, **10 labeled cases**, **1 run per condition per version**), limiting statistical power. Additionally, **ChatGPT helped assign the `human_kept` labels before the judge decisions were opened**, preserving blindness to the judge but introducing AI-assisted labeling rather than independent multi-human ground truth.
- **Next Step:** Enforce rubric consistency in `versions/judge.md` (any `names_ok`/`numbers_ok`/`negation_ok` failure must set `meaning_preserved = false`), log failed/retried calls in JSONL, and expand evaluation to ≥20 texts across multiple seeds with independent multi-human labels.
