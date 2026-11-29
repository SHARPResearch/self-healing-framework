/**
 * ThrashingComparisonCard.tsx
 * Compares unnecessary-action (thrashing) rates across modes.
 * Lower is better — thrashing is the failure mode RL is meant to suppress.
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Repeat } from "lucide-react";
import type { ModeMetrics } from "../data/useAblationResults";

interface ThrashingComparisonCardProps {
  results: Record<string, ModeMetrics>;
}

export function ThrashingComparisonCard({ results }: ThrashingComparisonCardProps) {
  const entries = Object.entries(results);
  const baseline = results.rule_only?.total_thrashing_events ?? 0;

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Repeat className="h-4 w-4 text-orange-600" />
          Thrashing events (unnecessary actions)
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
          {entries.map(([mode, metrics]) => {
            const delta = baseline - metrics.total_thrashing_events;
            const reduction = baseline > 0 ? (delta / baseline) * 100 : 0;

            return (
              <div key={mode} className="rounded-lg border border-border/60 p-3">
                <p className="text-[10px] font-mono text-muted-foreground">{mode}</p>
                <p className="mt-1 font-mono text-2xl leading-none">
                  {metrics.total_thrashing_events}
                </p>
                {mode !== "rule_only" && (
                  <p
                    className={`mt-1 text-[10px] ${
                      delta > 0 ? "text-green-700" : delta < 0 ? "text-red-700" : "text-muted-foreground"
                    }`}
                  >
                    {delta > 0 ? "▼" : delta < 0 ? "▲" : "="} {Math.abs(reduction).toFixed(0)}% vs baseline
                  </p>
                )}
                {mode === "rule_only" && (
                  <p className="mt-1 text-[10px] text-muted-foreground">baseline</p>
                )}
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}