/**
 * QValueChart.tsx
 * Visualizes the Q-values for all 11 recovery actions.
 * Uses a pure Tailwind CSS bar chart (no external charting library needed).
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BrainCircuit } from "lucide-react";

interface QValueChartProps {
  q_values: Record<string, number>;
}

export function QValueChart({ q_values }: QValueChartProps) {
  const entries = Object.entries(q_values);
  const max_val = Math.max(...entries.map(([, v]) => v), 1); // Avoid div by zero

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <BrainCircuit className="h-4 w-4 text-primary" />
          Action Q-Values
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-2.5">
          {entries.map(([action, value]) => {
            const percentage = (value / max_val) * 100;
            const is_best = value === max_val;
            
            return (
              <div key={action} className="space-y-1">
                <div className="flex items-center justify-between text-[11px]">
                  <span className={`font-mono font-medium ${is_best ? "text-primary" : "text-muted-foreground"}`}>
                    {action}
                  </span>
                  <span className="font-mono text-[10px]">{value.toFixed(2)}</span>
                </div>
                <div className="h-1.5 w-full rounded-full bg-secondary">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      is_best ? "bg-primary" : "bg-muted-foreground/40"
                    }`}
                    style={{ width: `${percentage}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}