/**
 * WinRateCard.tsx
 * Displays offline and shadow win rates with progress bars.
 * Shows whether the policy meets promotion criteria (§7.3).
 */
import { Progress } from "@/components/ui/progress";
import { CheckCircle2, XCircle } from "lucide-react";

interface WinRateCardProps {
  offline_win_rate: number;
  shadow_win_rate: number;
  offline_threshold: number;
  shadow_threshold: number;
}

export function WinRateCard({
  offline_win_rate,
  shadow_win_rate,
  offline_threshold,
  shadow_threshold,
}: WinRateCardProps) {
  const offline_passes = offline_win_rate >= offline_threshold;
  const shadow_passes = shadow_win_rate >= shadow_threshold;

  return (
    <div className="rounded-xl border border-border/60 p-4">
      <h3 className="text-sm font-semibold mb-3">Promotion Win Rates</h3>
      
      {/* Offline Win Rate */}
      <div className="space-y-2 mb-4">
        <div className="flex items-center justify-between text-xs">
          <span className="text-muted-foreground">Offline Win Rate</span>
          <div className="flex items-center gap-1">
            <span className="font-mono">{(offline_win_rate * 100).toFixed(1)}%</span>
            {offline_passes ? (
              <CheckCircle2 className="h-3.5 w-3.5 text-green-600" />
            ) : (
              <XCircle className="h-3.5 w-3.5 text-red-600" />
            )}
          </div>
        </div>
        <Progress value={offline_win_rate * 100} className="h-2" />
        <p className="text-[10px] text-muted-foreground">
          Threshold: {(offline_threshold * 100).toFixed(0)}% (Component 3 §7.3)
        </p>
      </div>

      {/* Shadow Win Rate */}
      <div className="space-y-2">
        <div className="flex items-center justify-between text-xs">
          <span className="text-muted-foreground">Shadow Win Rate</span>
          <div className="flex items-center gap-1">
            <span className="font-mono">{(shadow_win_rate * 100).toFixed(1)}%</span>
            {shadow_passes ? (
              <CheckCircle2 className="h-3.5 w-3.5 text-green-600" />
            ) : (
              <XCircle className="h-3.5 w-3.5 text-red-600" />
            )}
          </div>
        </div>
        <Progress value={shadow_win_rate * 100} className="h-2" />
        <p className="text-[10px] text-muted-foreground">
          Threshold: {(shadow_threshold * 100).toFixed(0)}% over 7 days
        </p>
      </div>
    </div>
  );
}