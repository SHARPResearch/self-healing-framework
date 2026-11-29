/**
 * ShadowTrainingPage.tsx
 * The "Shadow Training Gym" dashboard for Component 3.
 * Shows counterfactual rewards and promotion criteria status.
 */
import { AppShell } from "@/shared/layout/AppShell";
import { CounterfactualRewardChart } from "./components/CounterfactualRewardChart";
import { PromotionCriteriaChecklist } from "./components/PromotionCriteriaChecklist";
import { useShadowTrainingMetrics } from "./data/useShadowTraining";
import { Skeleton } from "@/components/ui/skeleton";
import { Eye, Clock, BarChart3 } from "lucide-react";

export function ShadowTrainingPage() {
  const { data: metrics, loading } = useShadowTrainingMetrics();

  if (loading || !metrics) {
    return (
      <AppShell pageTitle="Shadow Training">
        <div className="space-y-4">
          <Skeleton className="h-8 w-64" />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => <Skeleton key={i} className="h-24" />)}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Skeleton className="h-64" />
            <Skeleton className="h-64" />
          </div>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell pageTitle="Shadow Training">
      <div className="space-y-6">
        {/* Header */}
        <div>
          <h2 className="text-lg font-semibold flex items-center gap-2">
            Shadow Mode Training Gym
            <Eye className="h-5 w-5 text-primary" />
          </h2>
          <p className="text-sm text-muted-foreground mt-1">
            Monitoring counterfactual rewards and promotion readiness (Component 3 §7.2, §7.3)
          </p>
        </div>

        {/* Top Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="rounded-xl border border-border/60 p-4 flex items-start gap-3">
            <Clock className="h-5 w-5 text-primary mt-0.5" />
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Days in Shadow</p>
              <p className="font-mono text-2xl font-semibold mt-1">{metrics.days_in_shadow}</p>
            </div>
          </div>
          <div className="rounded-xl border border-border/60 p-4 flex items-start gap-3">
            <BarChart3 className="h-5 w-5 text-primary mt-0.5" />
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Shadow Episodes</p>
              <p className="font-mono text-2xl font-semibold mt-1">{metrics.total_shadow_episodes}</p>
            </div>
          </div>
          <div className="rounded-xl border border-border/60 p-4 flex items-start gap-3">
            <Eye className="h-5 w-5 text-yellow-600 mt-0.5" />
            <div>
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Current Status</p>
              <p className="font-mono text-2xl font-semibold mt-1 text-yellow-600">SHADOW_MODE</p>
            </div>
          </div>
        </div>

        {/* Main Content Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <CounterfactualRewardChart 
            reward_history={metrics.reward_history} 
            avg_reward={metrics.avg_counterfactual_reward} 
          />
          <PromotionCriteriaChecklist criteria={metrics.promotion_criteria} />
        </div>
      </div>
    </AppShell>
  );
}