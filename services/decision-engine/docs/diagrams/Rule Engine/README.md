# Rule Engine

The Rule Engine converts an anomaly plus dependency context into deterministic rule candidates. It covers the four concepts in the Component 2 report: isolated failure, upstream dependency failure, cascading failure, and root cause localization.

## Classification and Evaluation Flow

```mermaid
flowchart TD
    A["Anomaly event<br/>service_id, score, severity, timestamp"]
    B["Telemetry<br/>snapshots or live ring buffer"]
    C["Dependency graph<br/>upstream, downstream, health"]
    D["ContextBuilder.build()"]
    E["AnomalyContext<br/>anomaly + service + infra + app<br/>graph shape + health + centrality + blast"]
    F["classify(ctx)"]
    G{"Failure kind"}
    H["ISOLATED<br/>no unhealthy neighbor"]
    I["UPSTREAM<br/>dependency is unhealthy<br/>downstream is healthy"]
    J["CASCADING<br/>downstream consumers affected<br/>or both directions affected"]
    K["RuleRegistry<br/>enabled rules + applies_to"]
    L["RuleEngine.evaluate(ctx)"]
    M["Safe condition AST<br/>all / any / leaf<br/>gt, gte, lt, lte, eq, neq, in, not_in, contains"]
    N["RuleCandidate per match<br/>priority, action, params<br/>base risk, guardrails<br/>final confidence = 0.6 detection + 0.4 rule base"]
    O["Sorted candidates<br/>priority DESC, confidence DESC"]

    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    G --> I
    G --> J
    E --> L
    K --> L
    H --> L
    I --> L
    J --> L
    L --> M
    M --> N
    N --> O
```

## Root Cause Localization

```mermaid
flowchart TD
    A["Recent anomalies in time window"]
    B["Sort by detected_at earliest first"]
    C{"Only one anomaly?"}
    D["Return that service as root"]
    E["Build affected service set"]
    F["For each affected service<br/>read upstream and downstream from graph"]
    G{"Upstream partially healthy<br/>AND downstream affected?"}
    H["Strong root candidate<br/>score = affected downstream x criticality"]
    I{"No upstream or downstream affected?"}
    J["Weak isolated candidate"]
    K["Middleman candidate<br/>low weight"]
    L["Pick highest weight, then score, then earliest timestamp"]
    M["Fallback to earliest anomaly"]

    A --> B
    B --> C
    C -->|yes| D
    C -->|no| E
    E --> F
    F --> G
    G -->|yes| H
    G -->|no| I
    I -->|yes| J
    I -->|no| K
    H --> L
    J --> L
    K --> L
    L -->|no candidate| M
```

The current `poll_and_decide()` pipeline calls `classify()` and the Rule Engine. `localize_root_cause()` is implemented as a standalone module but is not yet invoked by the decision job.

## Pipeline Sequence

```mermaid
sequenceDiagram
    participant JOB as poll_and_decide
    participant CTX as ContextBuilder
    participant CLS as classify
    participant REG as RuleRegistry
    participant ENG as RuleEngine
    participant RC as localize_root_cause

    JOB->>CTX: build(anomaly, infra, app, recent_anomalies)
    CTX->>CTX: read graph neighbors, health, centrality, blast radius
    CTX-->>JOB: AnomalyContext
    JOB->>CLS: classify(ctx)
    CLS-->>JOB: ISOLATED / UPSTREAM / CASCADING
    JOB->>REG: all()
    REG-->>JOB: enabled rules
    JOB->>ENG: evaluate(ctx)
    ENG->>ENG: applies_to filter, condition AST, confidence blend
    ENG-->>JOB: RuleCandidate list
    Note over JOB,RC: Root cause localization is available but not wired into the current job
```

## Failure Classification Rules

| Observed condition | Classification | Meaning |
|---|---|---|
| No anomalous graph neighbors | `ISOLATED` | The incident appears limited to this service. |
| Upstream unhealthy, downstream healthy | `UPSTREAM` | The service is likely a victim of a dependency it calls. |
| Downstream unhealthy, upstream healthy | `CASCADING` | This service's failure is propagating to consumers. |
| Upstream and downstream both unhealthy | `CASCADING` | A multi-service cascade is already in flight. |
| No anomaly | `NORMAL` | Nothing to classify. |

## Code Map

| Responsibility | Implementation |
|---|---|
| Context construction | `app/rules/context.py::ContextBuilder` |
| Metric path resolution | `app/rules/context.py::AnomalyContext.resolve()` |
| Failure classification | `app/rules/classifier.py::classify()` |
| Root cause localization | `app/core/root_cause.py::localize_root_cause()` |
| Rule model | `app/rules/models.py::Rule`, `RuleCandidate`, `LeafCondition`, `AllCondition`, `AnyCondition` |
| Rule registry | `app/rules/registry.py::RuleRegistry` |
| Seeded rules | `app/rules/seeds.py`, `app/rules/generic_rules.py` |
| Rule evaluation | `app/rules/engine.py::RuleEngine` |
| Condition evaluation | `app/rules/engine.py::_eval_condition()`, `_eval_leaf()` |
| Rule persistence | `app/rules/repository.py::RuleRepository` |
| Rule validation | `app/rules/validation.py::validate_rule_payload()` |

## Implementation Notes

- Condition evaluation is an AST walker. It does not use `eval()` or `exec()`.
- A rule is skipped when disabled or when `applies_to` does not match the service layer or service id.
- `RuleCandidate.final_confidence` is `0.6 * detection_confidence + 0.4 * rule_base_confidence`.
- Candidates are ordered by descending priority, then descending confidence.
- The Rule Engine does not calculate severity, select actions, validate policy, or execute actions; those are separate stages.
