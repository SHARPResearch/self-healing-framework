/**
 * ArbitrationStats.tsx
 * Displays summary statistics of the arbitration decisions.
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Scale, Brain, Gavel, GitCompareArrows } from "lucide-react";
import type { ArbitrationTrace } from "../data/useArbitrationTraces";

interface ArbitrationStatsProps {
  traces: ArbitrationTrace[];
}

export function ArbitrationStats({ traces }: ArbitrationStatsProps) {
  const rl_wins = traces.filter(t => t.arbitration.winning_engine === "RL_ENGINE").length;
  const rule_wins = traces.filter(t => t.arbitration.winning_engine === "RULE_ENGINE").length;
  const avg_rl_conf = traces.length > 0 
    ? (traces.reduce((acc, t) => acc + t.rl_recommendation.confidence, 0) / traces.length) * 100 
    : 0;

  const stats = [
    { label: "Total Decisions", value: traces.length, icon: Gavel, color: "text-blue-600" },
    { label: "RL Engine Wins", value: rl_wins, icon: Brain, color: "text-purple-600" },
    { label: "Rule Engine Wins", value: rule_wins, icon: Scale, color: "text-orange-600" },
    { label: "Avg RL Confidence", value: `${avg_rl_conf.toFixed(1)}%`, icon: GitCompareArrows, color: "text-green-600" },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {stats.map((stat) => (
        <Card key={stat.label}>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
              {stat.label}
            </CardTitle>
            <stat.icon className={`h-4 w-4 ${stat.color}`} />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold font-mono">{stat.value}</div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}