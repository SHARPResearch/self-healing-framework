/**
 * useArbitrationTraces.ts
 * Fetches the live feed of arbitration decisions from the backend.
 */
import { usePoll } from "@/hooks/usePoll";

export interface ArbitrationTrace {
  decision_id: string;
  timestamp: string;
  rule_recommendation: { action: string; confidence: number; policy_outcome: string };
  rl_recommendation: { action: string; confidence: number };
  context: { severity: string; anomaly_kind: string };
  arbitration: {
    winning_action: string;
    winning_engine: "RULE_ENGINE" | "RL_ENGINE";
    mode: "hybrid" | "rule_only" | "rl_preferred" | "rule_preferred";
    reason: string;
  };
}

// Mock API call (matches the structure of outputs/arbitration_traces.json)
export async function fetchArbitrationTraces(): Promise<ArbitrationTrace[]> {
  await new Promise((resolve) => setTimeout(resolve, 400));
  
  return [
    {
      decision_id: "DEC-2026-11-29-001",
      timestamp: new Date().toISOString(),
      rule_recommendation: { action: "RESTART_POD", confidence: 0.92, policy_outcome: "AUTO_EXECUTE" },
      rl_recommendation: { action: "SCALE_UP", confidence: 0.75 },
      context: { severity: "HIGH", anomaly_kind: "CPU_SPIKE" },
      arbitration: {
        winning_action: "RESTART_POD",
        winning_engine: "RULE_ENGINE",
        mode: "hybrid",
        reason: "Time-critical: Severity is HIGH"
      }
    },
    {
      decision_id: "DEC-2026-11-29-002",
      timestamp: new Date(Date.now() - 60000).toISOString(),
      rule_recommendation: { action: "NO_ACTION", confidence: 0.45, policy_outcome: "SHADOW_MODE" },
      rl_recommendation: { action: "FLUSH_CACHE", confidence: 0.88 },
      context: { severity: "MEDIUM", anomaly_kind: "MEMORY_LEAK" },
      arbitration: {
        winning_action: "FLUSH_CACHE",
        winning_engine: "RL_ENGINE",
        mode: "hybrid",
        reason: "Adaptive signal: Severity is MEDIUM and RL is confident"
      }
    }
  ];
}

export function useArbitrationTraces() {
  return usePoll(() => fetchArbitrationTraces(), {
    pollMs: 5000, // Poll every 5 seconds for live feed
    key: "arbitration-traces",
  });
}