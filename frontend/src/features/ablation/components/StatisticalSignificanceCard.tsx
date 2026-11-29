/**
 * StatisticalSignificanceCard.tsx
 * Renders the Wilcoxon signed-rank verdict — the proof it wasn't luck.
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Sigma, CheckCircle2, XCircle } from "lucide-react";
import type { StatisticalResults } from "../data/useAblationResults";

interface StatisticalSignificanceCardProps {
  stats: StatisticalResults;
  hypothesis: string;
}

export function StatisticalSignificanceCard({
  stats,
  hypothesis,
}: StatisticalSignificanceCardProps) {
  const significant = stats.is_significant;

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Sigma className="h-4 w-4 text-primary" />
            Wilcoxon signed-rank test
          </CardTitle>
          <Badge
            variant="outline"
            className={
              significant
                ? "bg-green-500/10 text-green-700 border-green-500/20"
                : "bg-red-500/10 text-red-700 border-red-500/20"
            }
          >
            {significant ? (
              <CheckCircle2 className="mr-1 h-3 w-3" />
            ) : (
              <XCircle className="mr-1 h-3 w-3" />
            )}
            {significant ? "SIGNIFICANT" : "NOT SIGNIFICANT"}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="grid grid-cols-3 gap-2">
          <div className="rounded-lg border border-border/60 p-2">
            <p className="text-[9px] uppercase tracking-wider text-muted-foreground">p-value</p>
            <p className="font-mono text-lg">{stats.p_value.toFixed(4)}</p>
          </div>
          <div className="rounded-lg border border-border/60 p-2">
            <p className="text-[9px] uppercase tracking-wider text-muted-foreground">alpha</p>
            <p className="font-mono text-lg">{stats.alpha.toFixed(2)}</p>
          </div>
          <div className="rounded-lg border border-border/60 p-2">
            <p className="text-[9px] uppercase tracking-wider text-muted-foreground">improvement</p>
            <p className="font-mono text-lg text-green-700">
              {stats.improvement_percentage.toFixed(1)}%
            </p>
          </div>
        </div>

        <div className="space-y-1 text-[11px] text-muted-foreground">
          <div className="flex justify-between">
            <span>Median baseline MTTR</span>
            <span className="font-mono text-foreground">{stats.median_baseline_mttr.toFixed(2)}s</span>
          </div>
          <div className="flex justify-between">
            <span>Median adaptive MTTR</span>
            <span className="font-mono text-foreground">{stats.median_adaptive_mttr.toFixed(2)}s</span>
          </div>
          <div className="flex justify-between">
            <span>Test statistic</span>
            <span className="font-mono text-foreground">{stats.statistic.toFixed(2)}</span>
          </div>
        </div>

        <p className="rounded-lg bg-muted p-2 text-[11px]">
          <span className="font-medium text-foreground">{hypothesis}: </span>
          {significant
            ? `Rejected null hypothesis (p < ${stats.alpha}). The MTTR reduction is statistically real, not sampling luck.`
            : `Failed to reject null hypothesis (p >= ${stats.alpha}). No proven difference between engines.`}
        </p>
      </CardContent>
    </Card>
  );
}