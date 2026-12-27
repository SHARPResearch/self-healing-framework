import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Brain,
  CheckCircle2,
  Clock3,
  Cpu,
  Eye,
  GitBranch,
  Shield,
  Sliders,
  UserCheck,
  Workflow,
  Zap,
} from "lucide-react";
import { AppShell } from "@/shared/layout/AppShell";
import { cn } from "@/lib/utils";
import { usePoll } from "@/hooks/usePoll";
import {
  fetchAnomaliesWithDecisions,
  fetchDecisions,
  fetchExecutions,
  fetchGraph,
} from "@/lib/api";
import { formatClock } from "./lib/format";

const LINKS = [
  { to: "/anomalies", label: "Anomalies", detail: "Detections with joined decisions", icon: AlertTriangle, tone: "text-status-warn" },
  { to: "/decisions", label: "Decisions", detail: "Rule selection and policy outcome", icon: Zap, tone: "text-primary" },
  { to: "/executions", label: "Executions", detail: "Executor results and guardrails", icon: Cpu, tone: "text-status-healthy" },
  { to: "/escalations", label: "Escalations", detail: "Human-in-the-loop approvals", icon: UserCheck, tone: "text-status-escalated" },
  { to: "/dependency-graph", label: "Dependency graph", detail: "Live call graph and blast radius", icon: GitBranch, tone: "text-blue-500" },
  { to: "/shadow", label: "Shadow mode", detail: "Counterfactual action review", icon: Eye, tone: "text-violet-500" },
  { to: "/rules", label: "Rules", detail: "Priorities, conditions and actions", icon: Sliders, tone: "text-amber-500" },
  { to: "/rl-policy", label: "RL Policy", detail: "Dueling DQN and GCN state embedding", icon: Brain, tone: "text-cyan-500" },
];

const outcomeTone: Record<string, string> = {
  AUTO_EXECUTE: "bg-status-healthy/12 text-status-healthy border-status-healthy/30",
  SHADOW_MODE: "bg-status-shadow/12 text-status-shadow border-status-shadow/30",
  HUMAN_LOOP: "bg-status-escalated/12 text-status-escalated border-status-escalated/30",
  BLOCK: "bg-status-critical/12 text-status-critical border-status-critical/30",
  NO_RULE_MATCHED: "bg-muted text-muted-foreground border-border/60",
  UNVALIDATED: "bg-muted text-muted-foreground border-border/60",
  ERROR: "bg-status-critical/12 text-status-critical border-status-critical/30",
};

export function DecisionEnginePage() {
  const anomalies = usePoll(() => fetchAnomaliesWithDecisions(200), { pollMs: 15000, key: "decision-engine-anomalies" });
  const decisions = usePoll(() => fetchDecisions(200), { pollMs: 15000, key: "decision-engine-decisions" });
  const executions = usePoll(() => fetchExecutions(200), { pollMs: 15000, key: "decision-engine-executions" });
  const graph = usePoll(() => fetchGraph(), { pollMs: 15000, key: "decision-engine-graph" });

  const anomalyRows = anomalies.data ?? [];
  const decisionRows = decisions.data ?? [];
  const executionRows = executions.data ?? [];
  const graphData = graph.data;

  const undecided = anomalyRows.filter((row) => !row.decision_id).length;
  const blocked = decisionRows.filter((d) => d.policy.outcome === "BLOCK").length;
  const humanLoop = decisionRows.filter((d) => d.policy.outcome === "HUMAN_LOOP").length;
  const failedExec = executionRows.filter((e) => e.status === "FAILED").length;
  const successExec = executionRows.filter((e) => e.status === "SUCCESS" || e.status === "DRY_RUN").length;

  const tiles = [
    { label: "Anomalies", value: anomalyRows.length, sub: `${undecided} waiting for decision`, icon: AlertTriangle, tone: "text-status-warn bg-status-warn/10" },
    { label: "Decisions", value: decisionRows.length, sub: `${blocked} blocked, ${humanLoop} human-loop`, icon: Zap, tone: "text-primary bg-primary/10" },
    { label: "Executions", value: executionRows.length, sub: `${successExec} ok, ${failedExec} failed`, icon: Cpu, tone: "text-status-healthy bg-status-healthy/10" },
    { label: "Service graph", value: graphData?.nodes.length ?? 0, sub: `${graphData?.edges.length ?? 0} dependency edges`, icon: GitBranch, tone: "text-blue-500 bg-blue-500/10" },
  ];

  const recentDecisions = [...decisionRows]
    .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))
    .slice(0, 6);
  const recentExecutions = [...executionRows]
    .sort((a, b) => String(b.executed_at).localeCompare(String(a.executed_at)))
    .slice(0, 6);

  return (
    <AppShell pageTitle="Decision Engine">
      <div className="space-y-5">
        <section className="relative overflow-hidden rounded-2xl border border-border/60 bg-gradient-to-br from-card via-card to-primary/5 p-5">
          <div className="absolute -right-10 -top-10 size-40 rounded-full bg-primary/10 blur-3xl" />
          <div className="relative flex flex-wrap items-start justify-between gap-4">
            <div className="max-w-2xl">
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-2.5 py-1 text-[10px] font-medium tracking-wider text-primary uppercase">
                <Activity className="size-3" />
                Component 2 live control plane
              </div>
              <h2 className="text-xl font-semibold tracking-tight">Decision Engine overview</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                Trace every signal from anomaly detection to rule decision, guarded execution, and human review.
              </p>
            </div>
            <div className="flex flex-wrap gap-2 text-[11px]">
              <div className="rounded-lg border border-border/60 bg-background/70 px-3 py-2">
                <p className="text-muted-foreground">Topology</p>
                <p className="font-mono font-medium text-foreground">
                  {graphData ? `${graphData.source}` : "loading"}
                </p>
              </div>
              <div className="rounded-lg border border-border/60 bg-background/70 px-3 py-2">
                <p className="text-muted-foreground">Graph sync</p>
                <p className="font-mono font-medium text-foreground">
                  {graphData ? `${graphData.node_source}/${graphData.edge_source}` : "loading"}
                </p>
              </div>
              <div className="rounded-lg border border-border/60 bg-background/70 px-3 py-2">
                <p className="text-muted-foreground">Attention</p>
                <p className={cn("font-mono font-medium", undecided + failedExec + blocked > 0 ? "text-status-warn" : "text-status-healthy")}>
                  {undecided + failedExec + blocked > 0 ? `${undecided + failedExec + blocked} items` : "clear"}
                </p>
              </div>
            </div>
          </div>

          <div className="relative mt-4 grid gap-2 sm:grid-cols-4">
            {[
              { label: "Detect", value: anomalyRows.length, icon: AlertTriangle },
              { label: "Decide", value: decisionRows.length, icon: Workflow },
              { label: "Execute", value: executionRows.length, icon: Shield },
              { label: "Review", value: humanLoop, icon: UserCheck },
            ].map((step, i) => (
              <div key={step.label} className="flex items-center gap-3 rounded-xl border border-border/50 bg-background/60 px-3 py-2.5">
                <div className="flex size-8 items-center justify-center rounded-lg bg-muted text-muted-foreground">
                  <step.icon className="size-4" />
                </div>
                <div className="min-w-0">
                  <p className="text-[10px] uppercase tracking-wider text-muted-foreground">{i + 1}. {step.label}</p>
                  <p className="font-mono text-sm font-semibold">{step.value}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          {tiles.map((tile) => (
            <div key={tile.label} className="rounded-xl border border-border/60 bg-card/40 p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-[10px] font-medium tracking-wider text-muted-foreground uppercase">{tile.label}</p>
                  <p className="mt-2 font-mono text-2xl font-semibold leading-none">{tile.value}</p>
                  <p className="mt-2 text-[11px] text-muted-foreground">{tile.sub}</p>
                </div>
                <div className={cn("rounded-lg p-2", tile.tone)}>
                  <tile.icon className="size-4" />
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
          <div className="rounded-xl border border-border/60 bg-card/30 p-4">
            <div className="mb-3 flex items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold">Recent decisions</h3>
                <p className="text-[11px] text-muted-foreground">Latest rule outcomes and policy actions</p>
              </div>
              <Link to="/decisions" className="text-[11px] font-medium text-primary hover:underline">View all</Link>
            </div>
            <div className="space-y-2">
              {recentDecisions.length === 0 && (
                <div className="rounded-lg border border-dashed border-border/60 px-3 py-8 text-center text-xs text-muted-foreground">No decisions yet.</div>
              )}
              {recentDecisions.map((d) => (
                <Link key={d.decision_id} to={`/decisions?focus=${encodeURIComponent(d.decision_id)}`} className="flex items-center gap-3 rounded-lg border border-border/50 px-3 py-2.5 transition-colors hover:bg-accent/40">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <p className="truncate text-sm font-medium">{d.service_id}</p>
                      <span className="font-mono text-[10px] text-muted-foreground">{d.action}</span>
                    </div>
                    <p className="truncate font-mono text-[10px] text-muted-foreground">{d.decision_id}</p>
                  </div>
                  <span className={cn("rounded-full border px-2 py-0.5 font-mono text-[9px] font-medium", outcomeTone[d.policy.outcome ?? "UNVALIDATED"] ?? outcomeTone.UNVALIDATED)}>
                    {d.policy.outcome ?? "UNVALIDATED"}
                  </span>
                  <span className="hidden w-16 text-right font-mono text-[10px] text-muted-foreground sm:block">{formatClock(d.created_at)}</span>
                </Link>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-border/60 bg-card/30 p-4">
            <div className="mb-3 flex items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold">Execution status</h3>
                <p className="text-[11px] text-muted-foreground">What the executor actually did</p>
              </div>
              <Link to="/executions" className="text-[11px] font-medium text-primary hover:underline">View all</Link>
            </div>
            <div className="space-y-2">
              {recentExecutions.length === 0 && (
                <div className="rounded-lg border border-dashed border-border/60 px-3 py-8 text-center text-xs text-muted-foreground">No executions yet.</div>
              )}
              {recentExecutions.map((e) => (
                <div key={e.id} className="flex items-center gap-3 rounded-lg border border-border/50 px-3 py-2.5">
                  <div className={cn("mt-0.5 rounded-md p-1.5", e.status === "FAILED" ? "bg-status-critical/10 text-status-critical" : "bg-status-healthy/10 text-status-healthy")}>
                    {e.status === "FAILED" ? <AlertTriangle className="size-3.5" /> : <CheckCircle2 className="size-3.5" />}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <p className="truncate text-sm font-medium">{e.service_id}</p>
                      <span className="font-mono text-[10px] text-muted-foreground">{e.action}</span>
                    </div>
                    <p className="truncate text-[10px] text-muted-foreground">{e.message || e.decision_id}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-mono text-[10px] font-medium">{e.status}</p>
                    <p className="font-mono text-[10px] text-muted-foreground">{formatClock(e.executed_at)}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div>
          <div className="mb-3 flex items-center gap-2">
            <Clock3 className="size-4 text-muted-foreground" />
            <h3 className="text-sm font-semibold">Decision engine modules</h3>
          </div>
          <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-4">
            {LINKS.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className="group flex items-start gap-3 rounded-xl border border-border/60 bg-card/20 p-3 transition-all hover:-translate-y-0.5 hover:border-primary/30 hover:bg-accent/40"
              >
                <div className={cn("rounded-lg bg-muted p-2", link.tone)}>
                  <link.icon className="size-4" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{link.label}</p>
                  <p className="mt-0.5 text-[11px] leading-relaxed text-muted-foreground">{link.detail}</p>
                </div>
                <ArrowUpRight className="size-3.5 text-muted-foreground transition-colors group-hover:text-primary" />
              </Link>
            ))}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
