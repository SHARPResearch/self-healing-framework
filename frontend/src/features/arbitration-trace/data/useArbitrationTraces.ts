/**
 * useArbitrationTraces.ts
 * Fetches the live feed of arbitration decisions from Component 3's trace server.
 * Falls back to mock data if the live server is unreachable (dev convenience).
 */
import { usePoll } from "@/hooks/usePoll";

export interface ArbitrationTrace {
  decision_id: string;
  timestamp: string;
  rule_recommendation: { action: string; confidence: number; policy_outcome: string };
  rl_recommendation: { action: string; confidence: number };
  context: { severity: string; anomaly_kind: string; service_id?: string };
  arbitration: {
    winning_action: string;
    winning_engine: "RULE_ENGINE" | "RL_ENGINE";
    mode: "hybrid" | "rule_only" | "rl_preferred" | "rule_preferred";
    reason: string;
  };
}

const MOCK_TRACES: ArbitrationTrace[] = [
  {
    decision_id: "MOCK-001",
    timestamp: new Date().toISOString(),
    rule_recommendation: { action: "RESTART_POD", confidence: 0.92, policy_outcome: "AUTO_EXECUTE" },
    rl_recommendation: { action: "SCALE_UP", confidence: 0.75 },
    context: { severity: "HIGH", anomaly_kind: "CPU_SPIKE" },
    arbitration: {
      winning_action: "RESTART_POD",
      winning_engine: "RULE_ENGINE",
      mode: "hybrid",
      reason: "Time-critical: Severity is HIGH",
    },
  },
];

const TRACE_SERVER_URL = "http://localhost:8003";

export async function fetchArbitrationTraces(): Promise<ArbitrationTrace[]> {
  try {
    const res = await fetch(`${TRACE_SERVER_URL}/api/arbitration/traces?limit=50`, {
      signal: AbortSignal.timeout(3000),
    });
    if (!res.ok) throw new Error(`Trace server returned ${res.status}`);
    const data = await res.json();
    return Array.isArray(data) && data.length > 0 ? data : MOCK_TRACES;
  } catch {
    // Graceful degradation: show mock data if live server is down
    return MOCK_TRACES;
  }
}

export function useArbitrationTraces() {
  return usePoll(() => fetchArbitrationTraces(), {
    pollMs: 5000,
    key: "arbitration-traces",
  });
}