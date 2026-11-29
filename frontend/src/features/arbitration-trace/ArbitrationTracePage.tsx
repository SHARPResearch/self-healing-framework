/**
 * ArbitrationTracePage.tsx
 * The "Referee's Replay" dashboard for Component 3.
 * Shows live arbitration decisions between the Rule Engine and RL Engine.
 */
import { AppShell } from "@/shared/layout/AppShell";
import { ArbitrationStats } from "./components/ArbitrationStats";
import { TraceTable } from "./components/TraceTable";
import { useArbitrationTraces } from "./data/useArbitrationTraces";
import { Skeleton } from "@/components/ui/skeleton";
import { Gavel } from "lucide-react";

export function ArbitrationTracePage() {
  const { data: traces, loading } = useArbitrationTraces();

  if (loading || !traces) {
    return (
      <AppShell pageTitle="Arbitration Traces">
        <div className="space-y-4">
          <Skeleton className="h-8 w-64" />
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-24" />)}
          </div>
          <Skeleton className="h-64 w-full" />
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell pageTitle="Arbitration Traces">
      <div className="space-y-6">
        {/* Header */}
        <div>
          <h2 className="text-lg font-semibold flex items-center gap-2">
            Hybrid Arbitration Live Feed
            <Gavel className="h-5 w-5 text-primary" />
          </h2>
          <p className="text-sm text-muted-foreground mt-1">
            Real-time decisions between the Rule Engine and RL Engine (Component 3 §8.2)
          </p>
        </div>

        {/* Summary Stats */}
        <ArbitrationStats traces={traces} />

        {/* Detailed Table */}
        <TraceTable traces={traces} />
      </div>
    </AppShell>
  );
}