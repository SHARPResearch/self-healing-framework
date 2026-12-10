# Execution and Authentication

The Execution and Auth stage turns an approved decision into a real recovery action. It uses a Kubernetes client with explicit authentication, idempotent action handlers, and an audit trail. OIDC workload identity is the future extension described in the report.

## Execution Architecture

```mermaid
flowchart TD
    D["Decision<br/>policy AUTO_EXECUTE<br/>action, service, params"]
    F["get_executor()"]
    DRY{"KUBERNETES_DRY_RUN?"}
    NOOP["NoopExecutor<br/>NOT_IMPLEMENTED<br/>intent recorded only"]
    AUTHQ{"Explicit auth configured?"}
    AUTHREQ["AuthRequiredExecutor<br/>SKIPPED<br/>KUBERNETES_AUTH_REQUIRED"]
    KE["KubernetesExecutor"]
    LOAD["Auth loader<br/>bearer token<br/>or explicit kubeconfig<br/>or allowed in-cluster ServiceAccount"]
    DISPATCH{"ActionType"}
    RESTART["RESTART_POD<br/>delete matching pods"]
    SCALE["SCALE_UP / SCALE_DOWN<br/>patch Deployment replicas"]
    ROLLBACK["ROLLBACK<br/>restore previous ReplicaSet image"]
    CIRCUIT["OPEN_CIRCUIT / CLOSE_CIRCUIT<br/>patch YARP traffic weight"]
    CACHE["FLUSH_CACHE<br/>HTTP admin flush"]
    POOL["INCREASE_DB_POOL<br/>patch ConfigMap"]
    CONSUMER["SCALE_CONSUMERS<br/>patch consumer Deployment"]
    DRAIN["DRAIN_NODE<br/>cordon and drain node"]
    K8S["Kubernetes API"]
    YARP["YARP ConfigMap"]
    RESULT["ExecutionResult<br/>SUCCESS / FAILED / SKIPPED / DRY_RUN"]
    AUDIT["Audit and feedback<br/>executions table<br/>action_history<br/>Gmail notification"]

    D --> F
    F --> DRY
    DRY -->|true| NOOP
    DRY -->|false| AUTHQ
    AUTHQ -->|no| AUTHREQ
    AUTHQ -->|yes| KE
    KE --> LOAD
    LOAD --> DISPATCH
    DISPATCH --> RESTART
    DISPATCH --> SCALE
    DISPATCH --> ROLLBACK
    DISPATCH --> CIRCUIT
    DISPATCH --> CACHE
    DISPATCH --> POOL
    DISPATCH --> CONSUMER
    DISPATCH --> DRAIN
    RESTART --> K8S
    SCALE --> K8S
    ROLLBACK --> K8S
    CIRCUIT --> YARP
    CACHE --> K8S
    POOL --> K8S
    CONSUMER --> K8S
    DRAIN --> K8S
    K8S --> RESULT
    YARP --> RESULT
    NOOP --> RESULT
    AUTHREQ --> RESULT
    RESULT --> AUDIT
```

## Authentication Modes

```mermaid
flowchart LR
    START["KubernetesExecutor._load()"]
    T1["KUBERNETES_API_SERVER<br/>+ KUBERNETES_AUTH_TOKEN<br/>optional CA cert"]
    T2["KUBERNETES_KUBECONFIG_PATH<br/>explicit file"]
    T3["KUBERNETES_IN_CLUSTER = 1<br/>+ KUBERNETES_ALLOW_IN_CLUSTER = 1<br/>ServiceAccount token"]
    OIDC["OIDC workload identity<br/>future extension"]
    ERR["Refuse execution<br/>no auth configured"]

    START --> T1
    START --> T2
    START --> T3
    OIDC -.->|"future"| START
    START -.->|"none of the above"| ERR
```

## Execution Sequence

```mermaid
sequenceDiagram
    participant JOB as Decision Job
    participant EX as get_executor
    participant KE as KubernetesExecutor
    participant K8S as Kubernetes / YARP
    participant DB as Postgres
    participant MAIL as Gmail SMTP

    JOB->>EX: get_executor()
    alt dry run
        EX-->>JOB: NoopExecutor
        JOB->>JOB: record NOT_IMPLEMENTED
    else no explicit auth
        EX-->>JOB: AuthRequiredExecutor
        JOB->>JOB: record SKIPPED
    else explicit auth
        EX-->>JOB: KubernetesExecutor
        JOB->>KE: execute(decision)
        KE->>K8S: patch, delete, scale, or drain
        K8S-->>KE: success or exception
        KE-->>JOB: ExecutionResult
    end
    JOB->>DB: save execution row
    JOB->>DB: record action outcome
    JOB->>MAIL: notify execution result
```

## Action Mapping

| Action | Execution behavior |
|---|---|
| `RESTART_POD` | Delete all pods matching the service label; the ReplicaSet recreates them. |
| `SCALE_UP` | Increase Deployment replicas by the requested delta. |
| `SCALE_DOWN` | Decrease replicas, never below 1. |
| `ROLLBACK` | Restore the previous ReplicaSet image. |
| `OPEN_CIRCUIT` | Patch YARP traffic weight to 0 for the service. |
| `CLOSE_CIRCUIT` | Patch YARP traffic weight to 100 for the service. |
| `FLUSH_CACHE` | Call the service admin flush endpoint. |
| `INCREASE_DB_POOL` | Patch the database pool ConfigMap. |
| `SCALE_CONSUMERS` | Patch the consumer Deployment. |
| `DRAIN_NODE` | Cordon and drain a node; admin-level and gated. |
| `NOOP` | Do nothing. |

## Code Map

| Responsibility | Implementation |
|---|---|
| Executor selection | `app/decision/executor.py::get_executor()` |
| Explicit auth check | `app/decision/executor.py::kubernetes_auth_configured()` |
| Dry-run executor | `app/decision/executor.py::NoopExecutor` |
| Missing-auth executor | `app/decision/executor.py::AuthRequiredExecutor` |
| Kubernetes action handlers | `app/decision/executor_kubernetes.py::KubernetesExecutor` |
| Auth loading | `app/decision/executor_kubernetes.py::_load()` |
| Action dispatch | `app/decision/executor_kubernetes.py::_handler_for()` |
| Execution result model | `app/decision/executor.py::ExecutionResult`, `ExecutionStatus` |
| Pipeline wiring | `app/decision/job.py` section 7 |
| Audit persistence | `app/persistence/postgres.py::save_execution()`, `record_action_outcome()` |
| Execution notification | `app/notifications/emailer.py::notify_execution_result()` |

## Implementation Notes

- Execution auth is explicit. The engine never silently falls back to `~/.kube/config`.
- `KUBERNETES_DRY_RUN=true` returns `NoopExecutor`; `false` without auth returns `AuthRequiredExecutor`.
- The documented primary deployment method is an in-cluster ServiceAccount with namespace-scoped RBAC.
- The current auth loader supports bearer token plus API server, explicit kubeconfig, and explicitly allowed in-cluster token.
- OIDC workload identity is shown as future work and is not implemented.
- Idempotency is enforced in the guardrails layer before execution; Kubernetes declarative patches are also naturally repeatable.
- The user-facing design lists a separate rate limiter and circuit breaker. In the current code, the rate limit is implemented as `action_counter` (`max_per_hour`), and circuit breaking is implemented through the `OPEN_CIRCUIT` / `CLOSE_CIRCUIT` actions that patch YARP.
- Kubernetes errors are caught and returned as `ExecutionStatus.FAILED`; the job records the outcome in `action_history` so repeat failures can feed the risk classifier.
