import { AppShell } from "@/shared/layout/AppShell";
import { ArbitrationStats } from "./components/ArbitrationStats";
import { TraceTable } from "./components/TraceTable";
import { TraceFilterBar } from "./components/TraceFilterBar";
import { TraceDetailModal } from "./components/TraceDetailModal";
import { useArbitrationTraces } from "./data/useArbitrationTraces";
import { Skeleton } from "@/components/ui/skeleton";
import { Gavel } from "lucide-react";
import { useState, useMemo } from "react";
import type { ArbitrationTrace } from "./data/useArbitrationTraces";

export function ArbitrationTracePage() {
  const { data: traces, loading } = useArbitrationTraces();
  const [filter, setFilter] = useState<"all" | "rl" | "rule">("all");
  const [selectedTrace, setSelectedTrace] = useState<ArbitrationTrace | null>(null);

  const filteredTraces = useMemo(() => {
    if (!traces) return [];
    if (filter === "all") return traces;
    return traces.filter((t) => 
      filter === "rl" ? t.arbitration.winning_engine === "RL_ENGINE" : t.arbitration.winning_engine === "RULE_ENGINE"
    );
  }, [traces, filter]);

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
        <div>
          <h2 className="text-lg font-semibold flex items-center gap-2">
            Hybrid Arbitration Live Feed
            <Gavel className="h-5 w-5 text-primary" />
          </h2>
          <p className="text-sm text-muted-foreground mt-1">
            Real-time decisions between the Rule Engine and RL Engine (Component 3 §8.2)
          </p>
        </div>

        <ArbitrationStats traces={traces} />

        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold">Decision History</h3>
          <TraceFilterBar filter={filter} onFilterChange={setFilter} />
        </div>

        <TraceTable traces={filteredTraces} onRowClick={setSelectedTrace} />
        <TraceDetailModal trace={selectedTrace} onClose={() => setSelectedTrace(null)} />
      </div>
    </AppShell>
  );
}