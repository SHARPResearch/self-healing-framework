# Dependency Graph Manager

The Dependency Graph Manager owns the service-topology view used by the whole decision engine. Component 1 supplies the live Online Boutique topology through `GET /api/topology`; Component 2 loads it into an in-memory directed graph and derives centrality, blast radius, and service context from that one store.

## Design Target

```mermaid
flowchart LR
    TU["Topology Updater<br/>Kubernetes watch / topology events"]
    REDIS[("Redis Shared Graph Store<br/>full topology<br/>sharded by service domain<br/>versioned")]
    MEM[("In-Memory Graph Store<br/>shard-local read-through cache")]
    CENT["Centrality Calculator<br/>cached and incremental"]
    BLAST["Blast Radius Analyzer<br/>reverse-reachable set"]
    CTX["Context Builder<br/>upstream / downstream / health"]

    TU -->|"update / invalidate"| REDIS
    REDIS -->|"cache miss / refresh"| MEM
    MEM --> CENT
    MEM --> BLAST
    MEM --> CTX
```

This is the target described in the Component 2 report: Redis-backed, sharded, and versioned.

## Current Implementation

```mermaid
flowchart TD
    C1["Component 1<br/>GET /api/topology"]
    FETCH["fetch_topology()<br/>httpx, 3s timeout"]
    APPLY["_apply()<br/>normalise health<br/>validate nodes and edges"]
    SEED["seeds/topology.yaml<br/>fallback when C1 is unavailable"]
    STORE[("GraphStore singleton<br/>NetworkX DiGraph<br/>RLock-protected")]
    SNAP["snapshot()<br/>DependencyGraph"]
    CENT["CentralityCalculator<br/>0.7 in-degree + 0.3 betweenness<br/>normalised to [1.0, 2.0]"]
    BLAST["BlastRadiusAnalyzer<br/>reverse reachable + weighted impact"]
    CTX["ContextBuilder<br/>upstream, downstream, health, centrality, blast"]
    API["Graph API<br/>GET /api/graph/<br/>GET /api/graph/source<br/>GET /api/graph/centrality<br/>GET /api/graph/blast-radius/{service}<br/>POST /api/graph/refresh"]
    NEO[("Neo4j Aura<br/>Service -[:DEPENDS_ON]-> Service")]

    C1 --> FETCH
    FETCH -->|"payload accepted"| APPLY
    FETCH -->|"unavailable / unusable"| SEED
    SEED --> APPLY
    APPLY --> STORE
    STORE --> SNAP
    STORE --> CENT
    STORE --> BLAST
    STORE --> CTX
    STORE --> API
    SNAP -.->|"startup push"| NEO
```

## Refresh and Fallback Flow

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant T as integration.topology
    participant C1 as Component 1
    participant G as GraphStore
    participant N as Neo4j Aura

    S->>T: refresh_topology()
    alt refresh TTL still valid
        T-->>S: current source
    else TTL expired or forced
        T->>C1: GET /api/topology
        alt C1 returns usable payload
            C1-->>T: nodes, edges, version, node_source, edge_source
            T->>G: _apply(payload)
            T-->>S: source = component1
        else C1 unavailable and graph already live
            T-->>S: keep existing component1 graph
        else C1 unavailable and no live graph
            T->>G: load_static_topology(seeds/topology.yaml)
            T-->>S: source = seed
        end
    end
    Note over G,N: Neo4j is populated at startup from GraphStore.snapshot()
```

## Code Map

| Responsibility | Implementation |
|---|---|
| Live topology fetch | `app/integration/topology.py::fetch_topology()` |
| Graph replacement | `app/integration/topology.py::_apply()` |
| Source tracking | `TOPOLOGY_SOURCE`, `TOPOLOGY_NODE_SOURCE`, `TOPOLOGY_EDGE_SOURCE`, `TOPOLOGY_VERSION` |
| Refresh schedule | `start_topology_refresh()` every 60 seconds; `refresh_topology()` uses a 10 second TTL |
| In-memory graph | `app/core/graph_store.py::GraphStore` |
| Node and edge schema | `app/core/models.py::ServiceNode`, `DependencyEdge`, `DependencyGraph` |
| Centrality | `app/core/centrality.py::CentralityCalculator` |
| Blast radius | `app/core/blast_radius.py::BlastRadiusAnalyzer` and `app/decision/blast_analysis.py` |
| Context extraction | `app/rules/context.py::ContextBuilder` |
| Graph API | `app/api/routes/graph.py` |
| Persistent graph mirror | `app/persistence/neo4j.py::Neo4jStore` |
| Seed fallback | `app/topology/sources/static_source.py` |
| Kubernetes watch source | `app/topology/sources/kubernetes_source.py` |
| Topology updater placeholder | `app/topology/topology_updater.py` |

## Implementation Notes

- The live source of truth is Component 1, not the local seed.
- `GraphStore` is a process-local singleton; every service in Component 2 reads the same graph object.
- Neo4j is populated once at startup. `Neo4jStore.fetch_graph()` exists, but live cache refresh is currently from Component 1, not Neo4j.
- Redis shared graph storage, horizontal sharding, and shard-local caches are design targets and are not implemented in the current code.
- `TopologyUpdater` is currently a placeholder. The working update path is `integration/topology.py`.
- The graph version is Component 1's topology content hash, stored as metadata; it is not a per-node version counter.
