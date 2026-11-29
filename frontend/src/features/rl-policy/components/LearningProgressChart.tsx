/**
 * LearningProgressChart.tsx
 * Displays the DQN training loss history using a simple SVG line chart.
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TrendingDown } from "lucide-react";

interface LearningProgressChartProps {
  loss_history: number[];
}

export function LearningProgressChart({ loss_history }: LearningProgressChartProps) {
  if (!loss_history || loss_history.length === 0) {
    return (
      <Card>
        <CardHeader><CardTitle className="text-sm font-medium">Training Loss</CardTitle></CardHeader>
        <CardContent className="h-32 flex items-center justify-center text-xs text-muted-foreground">
          No training data available
        </CardContent>
      </Card>
    );
  }

  const max_loss = Math.max(...loss_history);
  const min_loss = Math.min(...loss_history);
  const range = max_loss - min_loss || 1;

  // Generate SVG points
  const width = 300;
  const height = 100;
  const points = loss_history
    .map((loss, i) => {
      const x = (i / (loss_history.length - 1)) * width;
      const y = height - ((loss - min_loss) / range) * (height - 10) - 5; // 5px padding
      return `${x},${y}`;
    })
    .join(" ");

  const first_loss = loss_history[0];
  const last_loss = loss_history[loss_history.length - 1];
  const improvement = ((first_loss - last_loss) / first_loss) * 100;

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <TrendingDown className="h-4 w-4 text-green-600" />
            Training Loss
          </CardTitle>
          <span className="text-[10px] font-mono text-green-600 bg-green-500/10 px-1.5 py-0.5 rounded">
            ▼ {improvement.toFixed(1)}%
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
          <span>Step 0</span>
          <span>Step {loss_history.length - 1}</span>
        </div>
      </CardContent>
    </Card>
  );
}