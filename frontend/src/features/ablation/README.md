# Ablation Study Results (Component 3 Frontend)

Visualises **Ablation Study C** — the comparison of the four arbitration modes
defined in Component 3 §8.3, used to test **Hypothesis H4**.

## Data source
`data/useAblationResults.ts` mirrors `adaptive-pipeline/outputs/evaluation_report.json`,
produced by:
- `AblationRunner` → per-mode avg MTTR + thrashing events
- `StatisticalAnalyzer` → Wilcoxon signed-rank p-value
- `EvaluationReportGenerator` → conclusion string

## Visualisations
1. **MTTR comparison** — 4 bars, fastest mode badged, hybrid highlighted.
2. **Wilcoxon card** — p-value vs alpha, median MTTRs, null-hypothesis verdict.
3. **Thrashing comparison** — unnecessary-action counts vs the rule_only baseline.

## Why Wilcoxon (not t-test)
MTTR distributions are right-skewed and non-normal. The paired non-parametric
signed-rank test is the correct choice for 50 paired fault episodes.