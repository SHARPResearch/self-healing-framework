# Severity and Action

This stage combines two outputs: how serious the incident is, and which recovery action should be proposed. Severity is centrality- and blast-radius-weighted. Action selection is deterministic: highest rule priority, then highest confidence, then blast-radius risk enrichment.

## Severity and Action Flow

```mermaid
flowchart TD
    A["Anomaly severity label<br/>low / medium / high"]
    B["Base severity<br/>low 0.3<br/>medium 0.6<br/>high 0.9"]
    C["CentralityCalculator<br/>centrality in [1.0, 2.0]"]
    D["BlastRadiusAnalyzer<br/>blast factor in [1.0, 1.5]"]
    E["compute_severity()<br/>effective = base x centrality x blast factor"]
    F["Normalise by 2.7"]
    G{"Normalised score"}
    H["LOW<br/>below 0.35"]
    I["MEDIUM<br/>0.35 to below 0.55"]
    J["HIGH<br/>0.55 to below 0.75"]
    K["CRITICAL<br/>0.75 and above"]
    L["RuleCandidate list<br/>priority, confidence, base risk, action"]
    M["select_action()<br/>priority DESC, confidence DESC, rule id"]
    N["Winning candidate"]
    O["select_recovery_action()<br/>blast analysis for target service and action"]
    P["BlastRadiusAnalysis<br/>size, factor, weighted impact<br/>members, hub or leaf<br/>action intrinsic risk"]
    Q["RecoveryAction<br/>action, params, service, confidence<br/>base risk, blast, guardrails<br/>effective risk = worse of base and blast"]

    A --> B
    C --> E
    D --> E
    B --> E
    E --> F
    F --> G
    G --> H
    G --> I
    G --> J
    G --> K
    L --> M
    M --> N
    N --> O
    O --> P
    P --> Q
```

## Blast Radius and Risk Enrichment

```mermaid
flowchart LR
    G[("Dependency Graph")]
    RR["reverse_reachable(service)<br/>NetworkX ancestors"]
    SIZE["size = number of services<br/>that depend on target"]
    FACTOR["factor = 1.0 + 0.5 x min(1, log10(size + 1) / 2)"]
    WEIGHT["weighted = sum(criticality x dependency strength)"]
    HUB{"size >= 5?"}
    LEAF{"size == 0?"}
    INT["intrinsic action risk<br/>restart 0.20<br/>scale up 0.15<br/>drain node 0.80"]
    REC["recommended risk<br/>LOW / MEDIUM / HIGH"]

    G --> RR
    RR --> SIZE
    RR --> WEIGHT
    SIZE --> FACTOR
    SIZE --> HUB
    SIZE --> LEAF
    FACTOR --> REC
    WEIGHT --> REC
    HUB --> REC
    LEAF --> REC
    INT --> REC
```

## Decision Stage Sequence

```mermaid
sequenceDiagram
    participant JOB as poll_and_decide
    participant ENG as RuleEngine
    participant SEL as select_recovery_action
    participant BA as BlastRadiusAnalyzerDecision
    participant SEV as compute_severity
    participant LOG as build_decision

    JOB->>ENG: evaluate(ctx)
    ENG-->>JOB: RuleCandidate list
    JOB->>SEL: select_recovery_action(candidates, service_id)
    SEL->>SEL: select_action: priority then confidence
    SEL->>BA: analyze(service_id, action, criticality)
    BA-->>SEL: BlastRadiusAnalysis
    SEL-->>JOB: RecoveryAction
    JOB->>LOG: build_decision(ctx, candidates)
    LOG->>SEV: compute_severity(anomaly, centrality, blast_factor)
    SEV-->>LOG: SeverityBreakdown
    LOG-->>JOB: Decision with severity and action
```

## Severity Labels

| Normalised severity | Label |
|---|---|
| `>= 0.75` | `CRITICAL` |
| `>= 0.55` | `HIGH` |
| `>= 0.35` | `MEDIUM` |
| `< 0.35` | `LOW` |

`effective_severity = base_severity × centrality × blast_factor`, with a maximum of `0.9 × 2.0 × 1.5 = 2.7`.

## Action Selection Rules

1. Sort candidates by priority descending.
2. Break priority ties by final confidence descending.
3. Break remaining ties by rule id.
4. Enrich the winner with action-aware blast-radius analysis.
5. Effective action risk is the worse of the rule's base risk and the blast-radius recommendation.

## Code Map

| Responsibility | Implementation |
|---|---|
| Severity calculation | `app/decision/severity.py::compute_severity()` |
| Severity model | `app/decision/models.py::SeverityBreakdown` |
| Candidate ranking | `app/decision/action_selector.py::select_action()` |
| Recovery action envelope | `app/decision/action_selector.py::RecoveryAction` |
| Action plus blast enrichment | `app/decision/action_selector.py::select_recovery_action()` |
| Decision-facing blast analysis | `app/decision/blast_analysis.py::BlastRadiusAnalyzerDecision` |
| Graph blast traversal | `app/core/blast_radius.py::BlastRadiusAnalyzer` |
| Decision assembly | `app/decision/log.py::build_decision()` |

## Implementation Notes

- Severity is computed from the anomaly label plus graph centrality and blast factor. It does not select the action.
- Action selection is deterministic for auditability.
- `BlastRadiusAnalyzerDecision` is action-aware: restarting a leaf pod and restarting a highly depended-on hub produce different risk recommendations.
- Intrinsic action risk values live in `_ACTION_INTRINSIC_RISK` in `app/decision/blast_analysis.py`.
- Blast radius uses reverse reachability (`nx.ancestors`), meaning services that transitively depend on the target.
