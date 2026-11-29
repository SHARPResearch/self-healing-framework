/**
 * RlPolicyPage.tsx
 * The main dashboard for Component 3 — Adaptive Learning Decision Engine.
 * Displays live policy status, win rates, Q-values, and training progress.
 */
import { AppShell } from "@/shared/layout/AppShell";
import { PolicyStatusBadge } from "./components/PolicyStatusBadge";
import { WinRateCard } from "./components/WinRateCard";
import { QValueChart } from "./components/QValueChart";
import { LearningProgressChart } from "./components/LearningProgressChart";
import { useRlPolicyMetrics } from "./data/useRlPolicyMetrics";
import { Skeleton } from "@/components/ui/skeleton";
import { Cpu, GitCompareArrows, ShieldCheck } from "lucide-react";

export function RlPolicyPage() {
  const { data: metrics, isLoading } = useRlPolicyMetrics();

  if (isLoading || !metrics) {
    return (
      <AppShell pageTitle="RL Policy Engine">
        <div className="space-y-4">
          <Skeleton className="h-8 w-64" />
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-32" />)}
          </div>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell pageTitle="RL Policy Engine">
      <div className="space-y-6">
        {/* Header Section */}
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold flex items-center gap-2">
              Adaptive Learning Decision Engine
              <PolicyStatusBadge status={metrics.status} />
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              Component 3 — Dueling DQN with Graph Convolutional State Embedding
            </p>
          </div>
          <div className="text-right">
            <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Policy Version</p>
            <p className="font-mono text-sm font-medium">{metrics.policy_version}</p>
          </div>
        </div>

        {/* Key Metrics Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="rounded-xl border border-border/60 p-4 flex items-start gap-3">
            <Cpu className="h-5 w-5 text-primary mt-0.5" />
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Total Episodes</p>
              <p className="font-mono text-2xl font-semibold mt-1">{metrics.total_episodes}</p>
            </div>
          </div>
          <div className="rounded-xl border border-border/60 p-4 flex items-start gap-3">
            <ShieldCheck className="h-5 w-5 text-green-600 mt-0.5" />
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Catastrophic Outcomes</p>
              <p className="font-mono text-2xl font-semibold mt-1">{metrics.catastrophic_outcomes}</p>
              <p className="text-[10px] text-green-600 mt-1">Zero-tolerance safety invariant</p>
            </div>
          </div>
          <div className="rounded-xl border border-border/60 p-4 flex items-start gap-3">
            <GitCompareArrows className="h-5 w-5 text-primary mt-0.5" />
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Arbitration Mode</p>
              <p className="font-mono text-2xl font-semibold mt-1 capitalize">{metrics.arbitration_mode}</p>
              <p className="text-[10px] text-muted-foreground mt-1">Configurable per §8.3</p>
            </div>
          </div>
        </div>

        {/* Charts and Cards Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <WinRateCard
            offline_win_rate={metrics.offline_win_rate}
            shadow_win_rate={metrics.shadow_win_rate}
            offline_threshold={0.60}
            shadow_threshold={0.55}
          />
          <QValueChart q_values={metrics.current_q_values} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <LearningProgressChart loss_history={metrics.training_loss_history} />
          
          {/* Policy Info Card */}
          <div className="rounded-xl border border-border/60 p-4">
            <h3 className="text-sm font-semibold mb-3">Model Architecture</h3>
            <ul className="space-y-2 text-xs text-muted-foreground">
              <li className="flex justify-between">
                <span>Network Type</span>
                <span className="font-mono text-foreground">Dueling DQN</span>
              </li>
              <li className="flex justify-between">
                <span>State Dimensions</span>
                <span className="font-mono text-foreground">~55-dim vector</span>
              </li>
              <li className="flex justify-between">
                <span>Graph Embedding</span>
                <span className="font-mono text-foreground">32-dim GCN</span>
              </li>
              <li className="flex justify-between">
                <span>Action Space</span>
                <span className="font-mono text-foreground">11 discrete actions</span>
              </li>
              <li className="flex justify-between">
                <span>Discount Factor (γ)</span>
                <span className="font-mono text-foreground">0.95</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </AppShell>
  );
}