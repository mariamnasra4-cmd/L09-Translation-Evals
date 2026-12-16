# Stage 10: Confusion Matrix Evaluation (Version A, n=10)

Positive class: `human_kept = yes`.

## Summary Metrics

| Method | TP | FP | FN | TN | Accuracy | Precision | Recall |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Judge (`meaning_preserved`) | 5 | 1 | 0 | 4 | 0.900 | 0.833 | 1.000 |
| Cosine (`cosine_sim >= 0.85`) | 5 | 1 | 0 | 4 | 0.900 | 0.833 | 1.000 |

## Per-Case Comparison

| id | human_kept | judge_score | judge_kept | judge_outcome | cosine_sim | cos>=0.85 | cosine_outcome |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `t1-char-0.4` | `yes` | 4 | `True` | `TP` | 0.9685 | `True` | `TP` |
| `t1-word-0.4` | `no` | 1 | `False` | `TN` | 0.5705 | `False` | `TN` |
| `t1-char-0.2` | `yes` | 4 | `True` | `TP` | 0.9676 | `True` | `TP` |
| `t4-word-0.4` | `no` | 1 | `False` | `TN` | 0.5825 | `False` | `TN` |
| `t2-char-0.4` | `no` | 2 | `True` | `FP` | 0.8809 | `True` | `FP` |
| `t2-char-0.2` | `yes` | 5 | `True` | `TP` | 0.9646 | `True` | `TP` |
| `t4-word-0.2` | `no` | 1 | `False` | `TN` | 0.7219 | `False` | `TN` |
| `t2-none-0` | `yes` | 5 | `True` | `TP` | 0.9735 | `True` | `TP` |
| `t2-word-0.2` | `no` | 1 | `False` | `TN` | 0.5679 | `False` | `TN` |
| `t3-none-0` | `yes` | 4 | `True` | `TP` | 0.9045 | `True` | `TP` |

## FP and FN in Translation Evaluation

- **False Positive (FP):** The evaluator marks a translation as meaning-preserving when a human judges that meaning was lost or corrupted (e.g., an entity name changed or subtle factual drift slipped past high embedding similarity). In production QA, FPs are risky because broken translations pass silently.
- **False Negative (FN):** The evaluator flags a translation as failing to preserve meaning when a human judges it acceptable (e.g., valid paraphrasing or stylistic shifts penalized too harshly). In production QA, FNs create unnecessary review work or reject good outputs.

## Observed Examples

- **FP example (`t2-char-0.4`, Judge (`meaning_preserved`)):** human_kept=`no`, judge `meaning_preserved`=`True` (score `2`), `cosine_sim`=`0.8809`, `levenshtein_sim`=`0.7786`.
  - *Original:* Veridian Systems announced yesterday a sweeping overhaul of its enterprise cloud division following months of rising infrastructure costs. Chief Technology Officer Nora Lindholm st...
  - *Final:* Meridian Systems announced a sweeping restructuring of its enterprise cloud division yesterday, following months of rising infrastructure costs. Chief Technology Officer Nora Lindh...
- **FN example:** None observed for either method.
