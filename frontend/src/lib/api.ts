// frontend\src\lib\api.ts

import { AUTH_ENABLED, clearAccessToken, getAccessToken } from "./auth";

const API_BASE = (
  import.meta.env.VITE_API_BASE ||
  (import.meta.env.PROD ? "" : "http://localhost:8000")
).replace(/\/$/, "");

async function send(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  const token = await getAccessToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  // When same-origin (sharp-web proxy), tag requests from the C2 client so /api/services
  // and other shared paths go to the decision engine instead of C1's /api/services.
  if (API_BASE === "") headers.set("X-Decision-Engine", "1");
  return fetch(`${API_BASE}${path}`, { ...init, headers });
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response = await send(path, init);
  if (response.status === 401 && AUTH_ENABLED) {
    clearAccessToken();
    response = await send(path, init);
  }
  if (!response.ok)
    throw new Error(`API request failed (${response.status}): ${path}`);
  return response.json() as Promise<T>;
}

// ─── Service catalog ───────────────────────────────────────────────
export interface ApiService {
  service_id: string;
  display_name: string;
  layer: "edge" | "bff" | "domain" | "data";
  team: string;
  tier: number;
  runtime: string;
  version: string;
  region: string;
  node_pool: string;
  replicas: number;
  health: string;
}

// ─── Anomaly (live, from mock) ─────────────────────────────────────
export interface ApiAnomaly {
  id: string;
  service_id: string;
  service_name?: string;
  anomaly_score: number;
  severity: "low" | "medium" | "high";
  metric?: string;
  actual_value?: number;
  expected_value?: number;
  detected_at: string;
  features?: Record<string, unknown>;
}

// ─── Anomaly (from DB) ─────────────────────────────────────────────
export interface ApiDbAnomaly {
  id: string;
  service_id: string;
  service_name: string | null;
  team: string | null;
  layer: string | null;
  anomaly_score: number;
  severity: "low" | "medium" | "high";
  metric: string | null;
  actual_value: number | null;
  expected_value: number | null;
  deviation_sigma: number | null;
  confidence: number | null;
  model_version: string | null;
  features: Record<string, unknown> | null;
  detected_at: string;
  snapshot_status: "pending" | "captured" | "failed";
  snapshot_from: string | null;
  snapshot_to: string | null;
  captured_at: string | null;
}

// ─── Evidence bundle ───────────────────────────────────────────────
export interface ApiInfraSnapshot {
  anomaly_id: string;
  time: string;
  service_id: string;
  cpu_usage_pct: number | null;
  mem_pct: number | null;
  mem_used_mb: number | null;
  mem_limit_mb: number | null;
  ready_pods: number | null;
  pod_count: number | null;
  restarts_last_5m: number | null;
  net_rx_kbps: number | null;
  net_tx_kbps: number | null;
}

export interface ApiAppSnapshot {
  anomaly_id: string;
  time: string;
  service_id: string;
  rps: number | null;
  throughput_bps: number | null;
  latency_p50: number | null;
  latency_p90: number | null;
  latency_p95: number | null;
  latency_p99: number | null;
  error_rate: number | null;
  status_2xx: number | null;
  status_3xx: number | null;
  status_4xx: number | null;
  status_5xx: number | null;
  active_conns: number | null;
  queue_depth: number | null;
  db_p95_ms: number | null;
  cache_hit_rate: number | null;
}

export interface ApiEvidenceBundle {
  anomaly: ApiDbAnomaly;
  infra_snapshots: ApiInfraSnapshot[];
  app_snapshots: ApiAppSnapshot[];
  counts: { infra: number; app: number };
}

// ─── Live infra + app ──────────────────────────────────────────────
export interface ApiInfra {
  service_id: string;
  pod_count: number;
  ready_pods: number;
  node: string;
}

export interface ApiApp {
  service_id: string;
  requests_per_sec: number;
  latency_ms: { p50: number; p95: number; p99: number };
  error_rate: number;
}

// ─── Graph ─────────────────────────────────────────────────────────
export interface ApiGraph {
  source: string;
  node_source: string;
  edge_source: string;
  version: string | null;
  nodes: Array<{
    id: string;
    name: string;
    namespace: string;
    criticality: number;
    health: string;
  }>;
  edges: Array<{
    source: string;
    target: string;
    strength: number;
    protocol: string;
    metadata?: Record<string, unknown>;
  }>;
}

// ─── Decisions API ─────────────────────────────────────────────
export interface ApiDecision {
  decision_id: string;
  anomaly_id: string;
  service_id: string;
  rule_id: string | null;
  rule_version: number | null;
  action: string;
  action_params: Record<string, any>;
  confidence: {
    detection: number;
    rule: number;
    final: number;
  };
  severity: {
    base_severity: number;
    centrality: number;
    blast_factor: number;
    effective_severity: number;
    normalized: number;
    label: string;
  };
  base_risk: string;
  blast_factor: number;
  centrality: number;
  selection: {
    selected: any;
    rejected: any[];
    strategy: string;
    reason: string;
  };
  context: {
    service_health: string;
    anomaly_kind: string;
    upstream: string[];
    downstream: string[];
    blast_members: string[];
  };
  policy: {
    outcome: string | null;
    reason: string | null;
  };
  /**
   * Per-stage wall-clock timings in milliseconds, written by
   * `decision/job.py` into `decision_log.context.timings` (queue_ms,
   * context_ms, classify_ms, rules_ms, selection_ms, severity_ms,
   * validation_ms, guardrails_ms, persist_ms). Absent on rows persisted
   * before the instrumentation landed — the run view renders those stages
   * as "—" rather than inventing a number.
   */
  timings?: Record<string, number> | null;
  /**
   * Component 1 provenance, written by the pipeline: the model version and
   * drift/quarantine phase the anomaly came from, plus which telemetry fed the
   * context (`telemetry_source: {infra, app}`). Absent on older rows.
   */
  component1?: Record<string, unknown> | null;
  created_at: string;
}

export interface ApiDecisionsRecentResponse {
  count: number;
  decisions: ApiDecision[];
}

export async function fetchDecisions(limit = 50): Promise<ApiDecision[]> {
  const res = await fetch(`${API_BASE}/api/decisions/recent?limit=${limit}`);
  if (!res.ok) throw new Error(`Failed to fetch decisions: ${res.status}`);
  const data: ApiDecisionsRecentResponse = await res.json();
  return data.decisions;
}

export async function fetchDecision(decisionId: string): Promise<ApiDecision> {
  const res = await fetch(`${API_BASE}/api/decisions/${decisionId}`);
  if (!res.ok) throw new Error(`Failed to fetch decision: ${res.status}`);
  return res.json();
}

// ─── Rules API (Hybrid Rule Management) ────────────────────────────
export type RuleStatus = "DRAFT" | "ACTIVE" | "ARCHIVED";

export interface ApiRuleConditionLeaf {
  metric: string;
  op: ">" | ">=" | "<" | "<=" | "==" | "!=" | "in" | "not_in" | "contains";
  value: unknown;
}
export interface ApiRuleConditionAll {
  all: ApiRuleCondition[];
}
export interface ApiRuleConditionAny {
  any: ApiRuleCondition[];
}
export type ApiRuleCondition =
  | ApiRuleConditionLeaf
  | ApiRuleConditionAll
  | ApiRuleConditionAny;

export interface ApiRuleThen {
  action: string;
  params: Record<string, unknown>;
  base_confidence: number;
  base_risk: "LOW" | "MEDIUM" | "HIGH";
}

export interface ApiRuleGuardrails {
  cooldown_seconds: number;
  max_per_hour: number;
  idempotency_key: string | null;
}

export interface ApiRuleAppliesTo {
  layers: string[];
  services: string[];
  exclude_services: string[];
}

export interface ApiRule {
  id: string;
  version: number;
  priority: number;
  description: string;
  enabled: boolean;
  applies_to: ApiRuleAppliesTo;
  when: ApiRuleCondition;
  then: ApiRuleThen;
  guardrails: ApiRuleGuardrails;
  tags: string[];
  is_default: boolean;
  is_template: boolean;
  created_by: string;
  owner_org_id?: string | null;
  status: RuleStatus;
  parent_rule_id: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface ApiRulesResponse {
  count: number;
  rules: ApiRule[];
}

export interface ApiRuleAuditEntry {
  id: number;
  rule_id: string;
  action: "CREATE" | "UPDATE" | "DELETE" | "TOGGLE" | "RELOAD";
  actor: string;
  diff: Record<string, unknown> | null;
  created_at: string;
}

export interface ApiRuleValidateResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
  rule: ApiRule | null;
  match_preview?: {
    total_anomalies: number;
    eligible_anomalies?: number;
    matched_count: number;
    matched_anomaly_ids?: string[];
    evaluation_errors?: number;
    message: string;
  };
}

export type RuleListFilter =
  | "all"
  | "default"
  | "custom"
  | "templates"
  | "archived";

async function ruleRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    let detail = `API request failed (${response.status}): ${path}`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (body?.detail?.message)
        detail = `${body.detail.message}: ${(body.detail.errors ?? []).join("; ")}`;
    } catch {
      /* keep the default message */
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export async function fetchRules(
  filter: RuleListFilter = "all",
): Promise<ApiRule[]> {
  const qs = filter === "all" ? "" : `?type=${filter}`;
  const data = await ruleRequest<ApiRulesResponse>(`/api/rules${qs}`);
  return data.rules;
}

export async function fetchRule(ruleId: string): Promise<ApiRule> {
  return ruleRequest<ApiRule>(`/api/rules/${encodeURIComponent(ruleId)}`);
}

export async function toggleRule(
  ruleId: string,
  enabled?: boolean,
  actor = "admin",
): Promise<{ ok: boolean; enabled: boolean; rule: ApiRule }> {
  const qs = enabled === undefined ? "" : `?enabled=${enabled}`;
  return ruleRequest(`/api/rules/${encodeURIComponent(ruleId)}/toggle${qs}`, {
    method: "POST",
    headers: { "X-Actor": actor },
  });
}

export async function patchRule(
  ruleId: string,
  patch: Partial<{
    priority: number;
    when: ApiRuleCondition;
    applies_to: ApiRuleAppliesTo;
    guardrails: ApiRuleGuardrails;
    enabled: boolean;
    description: string;
    status: RuleStatus;
    tags: string[];
  }>,
  actor = "admin",
): Promise<{ ok: boolean; changed: string[]; rule: ApiRule }> {
  return ruleRequest(`/api/rules/${encodeURIComponent(ruleId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "X-Actor": actor },
    body: JSON.stringify(patch),
  });
}

export async function createCustomRule(
  payload: Partial<ApiRule> & {
    id: string;
    description: string;
    when: ApiRuleCondition;
    then: ApiRuleThen;
  },
  actor = "user",
): Promise<{ ok: boolean; rule: ApiRule; warnings: string[] }> {
  return ruleRequest(`/api/rules/custom`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Actor": actor },
    body: JSON.stringify(payload),
  });
}

export async function deleteRule(
  ruleId: string,
  actor = "admin",
): Promise<void> {
  await ruleRequest(`/api/rules/${encodeURIComponent(ruleId)}`, {
    method: "DELETE",
    headers: { "X-Actor": actor },
  });
}

export async function validateRule(
  ruleId: string,
  payload: Record<string, unknown>,
  test = false,
  actor = "user",
): Promise<ApiRuleValidateResult> {
  const qs = test ? "?test=true" : "";
  return ruleRequest(`/api/rules/${encodeURIComponent(ruleId)}/validate${qs}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Actor": actor },
    body: JSON.stringify(payload),
  });
}

export async function fetchRuleAudit(
  ruleId: string,
): Promise<ApiRuleAuditEntry[]> {
  const data = await ruleRequest<{
    rule_id: string;
    count: number;
    entries: ApiRuleAuditEntry[];
  }>(`/api/rules/${encodeURIComponent(ruleId)}/audit`);
  return data.entries;
}

export async function fetchRuleTemplates(): Promise<ApiRule[]> {
  const data = await ruleRequest<ApiRulesResponse>(`/api/rules/templates`);
  return data.rules;
}

// ─── Runtime settings API ──────────────────────────────────────────
export type SettingType = "int" | "bool" | "str";
export type SettingSource = "db" | "env" | "default";

export interface ApiEngineSetting {
  key: string;
  value: number | boolean | string;
  source: SettingSource;
  type: SettingType;
  default: number | boolean | string;
  min: number | null;
  max: number | null;
  live: boolean;
  premium: boolean;
  group: string;
  label: string;
  help: string;
}

export interface ApiSettingsResponse {
  count: number;
  groups: string[];
  settings: ApiEngineSetting[];
}

export interface ApiSettingsUpdateResult {
  ok: boolean;
  changed: string[];
  requires_restart: string[];
  settings: ApiEngineSetting[];
}

export interface ApiSettingsAuditEntry {
  id: number;
  key: string;
  old_value: unknown;
  new_value: unknown;
  actor: string;
  created_at: string;
}

export interface ApiNotificationEntry {
  id: string;
  kind: string;
  anomaly_id: string | null;
  decision_id: string | null;
  service_id: string | null;
  recipient: string;
  sender: string | null;
  subject: string;
  status: "PENDING" | "SENT" | "FAILED" | "SKIPPED";
  error: string | null;
  created_at: string;
  sent_at: string | null;
}

/** The single hardcoded premium owner until real auth lands. */
export const PREMIUM_ACTOR = "dinildulneth123@gmail.com";

export async function fetchSettings(): Promise<ApiSettingsResponse> {
  return ruleRequest<ApiSettingsResponse>(`/api/settings`);
}

export async function updateSettings(
  patch: Record<string, number | boolean | string>,
  actor = PREMIUM_ACTOR,
): Promise<ApiSettingsUpdateResult> {
  return ruleRequest<ApiSettingsUpdateResult>(`/api/settings`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "X-Actor": actor },
    body: JSON.stringify(patch),
  });
}

export async function reloadSettings(
  actor = PREMIUM_ACTOR,
): Promise<{ ok: boolean; loaded: number }> {
  return ruleRequest(`/api/settings/reload`, {
    method: "POST",
    headers: { "X-Actor": actor },
  });
}

export async function fetchSettingsAudit(
  limit = 50,
): Promise<ApiSettingsAuditEntry[]> {
  const data = await ruleRequest<{
    count: number;
    entries: ApiSettingsAuditEntry[];
  }>(`/api/settings/audit?limit=${limit}`);
  return data.entries;
}

export async function fetchNotifications(
  limit = 50,
): Promise<ApiNotificationEntry[]> {
  const data = await ruleRequest<{
    count: number;
    entries: ApiNotificationEntry[];
  }>(`/api/settings/notifications?limit=${limit}`);
  return data.entries;
}

// ─── API functions ─────────────────────────────────────────────────
export async function fetchGraph(): Promise<ApiGraph> {
  return request<ApiGraph>("/api/graph/");
}

export async function fetchAnomalies(): Promise<ApiAnomaly[]> {
  return request<ApiAnomaly[]>("/api/anomalies/recent");
}

/** Anomalies from the DB with snapshot_status — used by /anomalies page */
export async function fetchDbAnomalies(limit = 100): Promise<ApiDbAnomaly[]> {
  return request<ApiDbAnomaly[]>(`/api/anomalies/recent?limit=${limit}`);
}

/** Full evidence bundle: anomaly + all infra/app snapshots */
export async function fetchAnomalyEvidence(
  anomalyId: string,
): Promise<ApiEvidenceBundle> {
  return request<ApiEvidenceBundle>(
    `/api/anomalies/${encodeURIComponent(anomalyId)}/evidence`,
  );
}

export async function fetchInfra(): Promise<ApiInfra[]> {
  return request<ApiInfra[]>("/api/infra");
}

export async function fetchApp<T = unknown>(): Promise<T> {
  return request<T>("/api/app");
}

export async function fetchServices(): Promise<ApiService[]> {
  return request<ApiService[]>("/api/services");
}

export async function runScenario<
  T = { scenario: string; health: Record<string, string> },
>(name: string): Promise<T> {
  return request<T>(`/api/mock/scenario/${encodeURIComponent(name)}`, {
    method: "POST",
  });
}

// ─── Copilot & Post-Mortem API ─────────────────────────────────
export interface CopilotQueryRequest {
  query: string;
  context?: Record<string, unknown>;
}

export interface CopilotSource {
  id: number;
  text: string;
  metadata: Record<string, unknown>;
  similarity: number;
}

export interface CopilotQueryResponse {
  query_id: string;
  response: string;
  sources: CopilotSource[];
  metrics: Record<string, number>;
  metadata: Record<string, unknown>;
}

export interface PostMortemReport {
  decision_id: string;
  markdown_report: string;
  generated_at: string;
  generation_latency_sec: number;
  status: string;
}

const getCopilotBase = () => import.meta.env.VITE_COPILOT_API_BASE ?? API_BASE;

export async function postCopilotQuery(
  payload: CopilotQueryRequest,
): Promise<CopilotQueryResponse> {
  const response = await fetch(`${getCopilotBase()}/api/chat/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok)
    throw new Error(`Copilot API request failed (${response.status})`);
  return response.json() as Promise<CopilotQueryResponse>;
}

export async function fetchPostMortems(): Promise<PostMortemReport[]> {
  const response = await fetch(`${getCopilotBase()}/api/postmortem`);
  if (!response.ok)
    throw new Error(`Post-mortems API request failed (${response.status})`);
  return response.json() as Promise<PostMortemReport[]>;
}

export async function fetchPostMortem(
  decisionId: string,
): Promise<PostMortemReport> {
  const response = await fetch(
    `${getCopilotBase()}/api/postmortem/${encodeURIComponent(decisionId)}`,
  );
  if (!response.ok)
    throw new Error(
      `Post-mortem detail API request failed (${response.status})`,
    );
  return response.json() as Promise<PostMortemReport>;
}

// ─── Decision run: side-effect tables ──────────────────────────────
// These are the four tables app/decision/ writes after a decision exists.
// The run view joins them by decision_id to reconstruct what actually
// happened after validation: guardrail verdict, execution, shadow record,
// and the human escalation with its three email attempts.

export type ExecutionStatus =
  | "SUCCESS"
  | "FAILED"
  | "DRY_RUN"
  | "SKIPPED"
  | "NOT_IMPLEMENTED"
  | (string & {});

export interface ApiExecutionRow {
  id: number;
  decision_id: string;
  service_id: string;
  action: string;
  status: ExecutionStatus;
  message: string | null;
  detail: Record<string, unknown> | null;
  executed_at: string;
}

/** One entry of `escalations.notifications[]` — one email attempt. */
export interface ApiEscalationAttempt {
  attempt: number;
  sent_at: string | null;
  subject?: string | null;
  sent?: boolean;
  error?: string | null;
  message_id?: string | null;
}

export type EscalationStatusKey =
  | "PENDING"
  | "AWAITING_HUMAN"
  | "RESOLVED"
  | "MANUAL_REQUIRED"
  | (string & {});

export interface ApiEscalationRow {
  id: string;
  decision_id: string;
  anomaly_id: string;
  service_id: string;
  status: EscalationStatusKey;
  attempt: number;
  max_attempts: number;
  notifications: ApiEscalationAttempt[] | null;
  response: {
    decision?: string;
    by?: string;
    at?: string;
    note?: string;
  } | null;
  failure_report: string | null;
  next_attempt_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApiShadowRow {
  id: string;
  decision_id: string;
  anomaly_id: string;
  service_id: string;
  candidate_action: string;
  confidence: number;
  risk: string;
  simulated_outcome: Record<string, unknown> | null;
  actual_outcome: Record<string, unknown> | null;
  verdict: string | null;
  learning: string | null;
  observed_at: string | null;
  resolved_at?: string | null;
  created_at: string;
}

/** `GET /api/anomalies/with-decisions` — one row per anomaly, decision columns LEFT JOINed. */
export interface ApiAnomalyDecisionRow extends ApiDbAnomaly {
  decision_id: string | null;
  decision_rule_id: string | null;
  decision_action: string | null;
  decision_final_conf: number | null;
  decision_effective_severity: number | null;
  decision_policy_outcome: string | null;
  decision_policy_reason: string | null;
  decision_created_at: string | null;
}

export async function fetchExecutions(
  limit = 100,
  serviceId?: string,
): Promise<ApiExecutionRow[]> {
  const qs = new URLSearchParams({ limit: String(limit) });
  if (serviceId) qs.set("service_id", serviceId);
  const data = await ruleRequest<{
    count: number;
    executions: ApiExecutionRow[];
  }>(`/api/executions?${qs.toString()}`);
  return data.executions ?? [];
}

export async function fetchEscalations(opts?: {
  status?: EscalationStatusKey;
  limit?: number;
}): Promise<ApiEscalationRow[]> {
  const qs = new URLSearchParams({ limit: String(opts?.limit ?? 100) });
  if (opts?.status) qs.set("status", opts.status);
  const data = await ruleRequest<{
    count: number;
    escalations: ApiEscalationRow[];
  }>(`/api/decisions/escalations?${qs.toString()}`);
  return data.escalations ?? [];
}

/** `POST /api/decisions/escalations/{id}/ack` — the operator's verdict. */
export async function acknowledgeEscalation(
  escalationId: string,
  decision: "APPROVED" | "REJECTED",
  actor: string,
  note = "",
): Promise<ApiEscalationRow> {
  const qs = new URLSearchParams({ decision, actor, note });
  const data = await ruleRequest<{ ok: boolean; escalation: ApiEscalationRow }>(
    `/api/decisions/escalations/${encodeURIComponent(escalationId)}/ack?${qs.toString()}`,
    { method: "POST" },
  );
  return data.escalation;
}

/** `POST /api/decisions/escalations/{id}/fire` — debug: run the next attempt now. */
export async function fireEscalation(
  escalationId: string,
): Promise<ApiEscalationRow | null> {
  const data = await ruleRequest<{
    ok: boolean;
    fired: number;
    escalation: ApiEscalationRow | null;
  }>(`/api/decisions/escalations/${encodeURIComponent(escalationId)}/fire`, {
    method: "POST",
  });
  return data.escalation;
}

export async function fetchShadowRecords(
  limit = 100,
  verdict?: string,
): Promise<ApiShadowRow[]> {
  const qs = new URLSearchParams({ limit: String(limit) });
  if (verdict) qs.set("verdict", verdict);
  const data = await ruleRequest<{ count: number; shadows: ApiShadowRow[] }>(
    `/api/decisions/shadow?${qs.toString()}`,
  );
  return data.shadows ?? [];
}

export async function fetchShadowMetrics(): Promise<Record<string, unknown>> {
  return ruleRequest<Record<string, unknown>>(`/api/decisions/shadow/metrics`);
}

export async function resolveShadow(
  shadowId: string,
  resolvedNaturally = true,
  resolutionTimeSec = 60,
): Promise<ApiShadowRow | null> {
  const qs = new URLSearchParams({
    resolved_naturally: String(resolvedNaturally),
    resolution_time_sec: String(resolutionTimeSec),
  });
  const data = await ruleRequest<{ ok: boolean; shadow: ApiShadowRow | null }>(
    `/api/decisions/shadow/${encodeURIComponent(shadowId)}/resolve?${qs.toString()}`,
    { method: "POST" },
  );
  return data.shadow;
}

export async function fetchAnomaliesWithDecisions(
  limit = 100,
): Promise<ApiAnomalyDecisionRow[]> {
  const data = await ruleRequest<{
    count: number;
    items: ApiAnomalyDecisionRow[];
  }>(`/api/anomalies/with-decisions?limit=${limit}`);
  return data.items ?? [];
}

export const API_URL = API_BASE;
