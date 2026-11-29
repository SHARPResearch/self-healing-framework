/**
 * CounterfactualRewardChart.tsx
 * Displays the trend of hypothetical rewards earned in Shadow Mode.
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TrendingUp, Award } from "lucide-react";

interface CounterfactualRewardChartProps {
  reward_history: number[];
  avg_reward: number;
}

export function CounterfactualRewardChart({ reward_history, avg_reward }: CounterfactualRewardChartProps) {
  if (!reward_history || reward_history.length === 0) {
    return (
      <Card>
        <CardHeader><CardTitle className="text-sm font-medium">Counterfactual Rewards</CardTitle></CardHeader>
        <CardContent className="h-32 flex items-center justify-center text-xs text-muted-foreground">
          No shadow episodes recorded yet
        </CardContent>
      </Card>
    );
  }

  const max_reward = Math.max(...reward_history, 1);
  const min_reward = Math.min(...reward_history, 0);
  const range = max_reward - min_reward || 1;

  // Generate SVG points
  const width = 300;
  const height = 100;
  const points = reward_history
    .map((reward, i) => {
      const x = (i / (reward_history.length - 1)) * width;
      const y = height - ((reward - min_reward) / range) * (height - 10) - 5;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Award className="h-4 w-4 text-yellow-600" />
            Counterfactual Rewards
          </CardTitle>
          <span className="text-[10px] font-mono text-green-600 bg-green-500/10 px-1.5 py-0.5 rounded flex items-center gap-1">
            <TrendingUp className="h-3 w-3" /> Avg: {avg_reward.toFixed(2)}
          </span>
        </div>
      </CardHeader>
      <CardContent>
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-24">
          <polyline
            fill="none"
            stroke="hsl(var(--primary))"
            strokeWidth="2"
            points={points}
            vectorEffect="non-scaling-stroke"
          />
        </svg>
        <div className="flex justify-between text-[10px] text-muted-foreground mt-1 font-mono">
          <span>Episode -10</span>
          <span>Latest</span>
        </div>
      </CardContent>
    </Card>
  );
}