/**
 * TraceDetailModal.tsx
 * Shows the full JSON context of an arbitration decision.
 */
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import type { ArbitrationTrace } from "../data/useArbitrationTraces";

interface TraceDetailModalProps {
  trace: ArbitrationTrace | null;
  onClose: () => void;
}

export function TraceDetailModal({ trace, onClose }: TraceDetailModalProps) {
  if (!trace) return null;

  return (
    <Dialog open={!!trace} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="font-mono text-sm">{trace.decision_id}</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          <div>
            <h4 className="text-xs font-semibold mb-1 text-muted-foreground">Context</h4>
            <pre className="bg-muted p-3 rounded-lg text-[11px] overflow-auto max-h-40">
              {JSON.stringify(trace.context, null, 2)}
            </pre>
          </div>
          <div>
            <h4 className="text-xs font-semibold mb-1 text-muted-foreground">Rule Recommendation</h4>
            <pre className="bg-muted p-3 rounded-lg text-[11px] overflow-auto max-h-40">
              {JSON.stringify(trace.rule_recommendation, null, 2)}
            </pre>
          </div>
          <div>
            <h4 className="text-xs font-semibold mb-1 text-muted-foreground">RL Recommendation</h4>
            <pre className="bg-muted p-3 rounded-lg text-[11px] overflow-auto max-h-40">
              {JSON.stringify(trace.rl_recommendation, null, 2)}
            </pre>
          </div>
          <div>
            <h4 className="text-xs font-semibold mb-1 text-muted-foreground">Final Arbitration</h4>
            <pre className="bg-primary/10 p-3 rounded-lg text-[11px] overflow-auto max-h-40 border border-primary/20">
              {JSON.stringify(trace.arbitration, null, 2)}
            </pre>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}