# Stage 11: Paired Permutation A/B Test (Version A vs. Version B)

- **Null hypothesis (H0):** Version B is not better than Version A (one-sided paired permutation test, 10,000 random sign flips, `seed = 0`, `alpha = 0.05`).
- **Matched pairs by `(text, noise, level)`:** 20
- **Missing cases:** None

## Results

| Metric | Mean A | Mean B | Mean Diff (B - A) | p-value | Effect Size (d_z) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `judge_score` | 2.8500 | 2.8000 | -0.0500 | 0.8138 | -0.0980 |
| `cosine_sim` | 0.7818 | 0.7880 | +0.0062 | 0.1769 | 0.2173 |

## Conclusion

At alpha = 0.05, we fail to reject H0 for both judge_score (p = 0.8138) and cosine_sim (p = 0.1769), so there is no statistically significant evidence that Version B outperforms Version A.
