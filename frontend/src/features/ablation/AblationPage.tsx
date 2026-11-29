/**
 * AblationPage.tsx
 * Science-fair poster for Ablation Study C (Hypothesis H4).
 */
import { AppShell } from "@/shared/layout/AppShell";
import { Skeleton } from "@/components/ui/skeleton";
import { FlaskConical } from "lucide-react";
import { useAblationResults } from "./data/useAblationResults";
import { MttrComparisonChart } from "./components/MttrComparisonChart";
import { StatisticalSignificanceCard } from "./components/StatisticalSignificanceCard";
import { ThrashingComparisonCard } from "./components/ThrashingComparisonCard";

export function AblationPage() {
  const { data, loading } = useAblationResults();

  if (loading || !data) {
    return (
      <AppShell pageTitle="Ablation Studies">
        <div className="space-y-4">
          <Skeleton className="h-8 w-72" />
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-48 w-full" />
        </div>
      </AppShell>
    );
  }

  const modes = data.ablation_study.results;

  return (
    <AppShell pageTitle="Ablation Studies">
      <div className="space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-lg font-semibold flex items-center gap-2">
              Ablation Study C — Arbitration Modes
              <FlaskConical className="h-5 w-5 text-primary" />
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              Hypothesis {data.hypothesis_tested}: hybrid arbitration reduces MTTR versus static rules
            </p>
          </div>
          <div className="text-right">
            <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Last run</p>
            <p className="font-mono text-[11px]">
              {new Date(data.timestamp).toLocaleString()}
            </p>
          </div>
        </div>

        <MttrComparisonChart results={modes} />

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <StatisticalSignificanceCard
            stats={data.statistical_analysis}
            hypothesis={data.hypothesis_tested}
          />
          <ThrashingComparisonCard results={modes} />
        </div>

        <div className="rounded-xl border border-primary/20 bg-primary/5 p-4">
          <h3 className="text-sm font-semibold mb-1">Conclusion</h3>
          <p className="text-xs text-muted-foreground leading-relaxed">{data.conclusion}</p>
        </div>
      </div>
    </AppShell>
  );
}