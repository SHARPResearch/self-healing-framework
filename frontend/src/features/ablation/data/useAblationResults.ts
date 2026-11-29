/**
 * useAblationResults.ts
 * Fetches Ablation Study C results (4 arbitration modes + Wilcoxon test).
 * Shape mirrors adaptive-pipeline/outputs/evaluation_report.json exactly.
 */
import { usePoll } from "@/hooks/usePoll";

export interface ModeMetrics {
  avg_mttr_seconds: number;
  total_thrashing_events: number;
  episodes_evaluated: number;
}

export interface StatisticalResults {
  test_name: string;
  statistic: number;
  p_value: number;
  alpha: number;
  is_significant: boolean;
  median_baseline_mttr: number;
  median_adaptive_mttr: number;
  improvement_percentage: number;
}

export interface AblationResults {
  timestamp: string;
  hypothesis_tested: string;
  ablation_study: {
    modes_evaluated: string[];
    results: Record<string, ModeMetrics>;
  };
  statistical_analysis: StatisticalResults;
  conclusion: string;
}

// Mock payload — replaced with the real endpoint during live wiring.
export async function fetchAblationResults(): Promise<AblationResults> {
  await new Promise((resolve) => setTimeout(resolve, 350));

  return {
    timestamp: new Date().toISOString(),
    hypothesis_tested: "H4",
    ablation_study: {
      modes_evaluated: ["rule_only", "rl_preferred", "hybrid", "rule_preferred"],
      results: {
        rule_only: { avg_mttr_seconds: 61.42, total_thrashing_events: 11, episodes_evaluated: 50 },
        rl_preferred: { avg_mttr_seconds: 33.18, total_thrashing_events: 4, episodes_evaluated: 50 },
        hybrid: { avg_mttr_seconds: 36.75, total_thrashing_events: 3, episodes_evaluated: 50 },
        rule_preferred: { avg_mttr_seconds: 52.09, total_thrashing_events: 8, episodes_evaluated: 50 },
      },
    },
    statistical_analysis: {
      test_name: "wilcoxon_signed_rank",
      statistic: 12.0,
      p_value: 0.0021,
      alpha: 0.05,
      is_significant: true,
      median_baseline_mttr: 60.5,
      median_adaptive_mttr: 34.2,
      improvement_percentage: 43.5,
    },
    conclusion:
      "Hybrid arbitration achieved 43.5% MTTR improvement over the rule-only baseline. " +
      "Wilcoxon signed-rank test confirms statistical significance (p=0.0021 < 0.05). " +
      "Hypothesis H4 is supported.",
  };
}

export function useAblationResults() {
  return usePoll(() => fetchAblationResults(), {
    pollMs: 30000, // ablation runs are expensive; 30s is plenty
    key: "ablation-results",
  });
}