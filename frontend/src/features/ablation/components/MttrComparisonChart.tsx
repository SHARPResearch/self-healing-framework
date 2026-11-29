/**
 * MttrComparisonChart.tsx
 * Side-by-side MTTR bars for all 4 arbitration modes (Ablation Study C).
 * Pure Tailwind — no charting dependency added to the bundle.
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Timer } from "lucide-react";
import type { ModeMetrics } from "../data/useAblationResults";

interface MttrComparisonChartProps {
  results: Record<string, ModeMetrics>;
}

const MODE_LABELS: Record<string, string> = {
  rule_only: "Rule only (baseline)",
  rl_preferred: "RL preferred",
  hybrid: "Hybrid (proposed)",
  rule_preferred: "Rule preferred",
};

export function MttrComparisonChart({ results }: MttrComparisonChartProps) {
  const entries = Object.entries(results);
  const maxMttr = Math.max(...entries.map(([, m]) => m.avg_mttr_seconds), 1);
  const bestMode = entries.reduce((best, cur) =>
    cur[1].avg_mttr_seconds < best[1].avg_mttr_seconds ? cur : best,
  )[0];

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Timer className="h-4 w-4 text-primary" />
          Mean Time To Recovery by arbitration mode
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {entries.map(([mode, metrics]) => {
            const pct = (metrics.avg_mttr_seconds / maxMttr) * 100;
            const isBest = mode === bestMode;
            const isProposed = mode === "hybrid";

            return (
              <div key={mode} className="space-y-1">
                <div className="flex items-center justify-between text-[11px]">
                  <span
                    className={`font-medium ${
                      isProposed ? "text-primary" : "text-muted-foreground"
                    }`}
                  >
                    {MODE_LABELS[mode] ?? mode}
                    {isBest && (
                      <span className="ml-2 rounded bg-green-500/10 px-1.5 py-0.5 text-[9px] text-green-700">
                        FASTEST
                      </span>
                    )}
                  </span>
                  <span className="font-mono">{metrics.avg_mttr_seconds.toFixed(2)}s</span>
                </div>
                <div className="h-2 w-full rounded-full bg-secondary">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      isBest ? "bg-green-600" : isProposed ? "bg-primary" : "bg-muted-foreground/40"
                    }`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <p className="text-[10px] text-muted-foreground">
                  {metrics.episodes_evaluated} episodes · {metrics.total_thrashing_events} thrashing events
                </p>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}