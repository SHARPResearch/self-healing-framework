import {
  forceCenter,
  forceCollide,
  forceLink,
  forceManyBody,
  forceSimulation,
  type SimulationNodeDatum,
} from "d3-force";
import type {
  GraphEdge,
  GraphNodeInput,
  PositionedEdge,
  PositionedNode,
} from "../types";

interface SimNode extends SimulationNodeDatum, GraphNodeInput {}

interface SimLink {
  source: string | SimNode;
  target: string | SimNode;
}

const BASE_RADIUS = 28;
const radiusFor = (criticality?: number) =>
  BASE_RADIUS + Math.round((criticality ?? 0.6) * 10);

/**
 * Runs the force simulation headless and returns settled positions.
 *
 * Doc4 P-13 warns against driving React state from simulation ticks. Rather
 * than mutating the SVG DOM directly (which would create a second source of
 * truth for positions and complicate the tooltip and click handlers), the
 * simulation is stopped up front and ticked synchronously to convergence, so
 * there are no ticks at render time at all. At this graph size that runs in
 * well under a frame.
 *
 * Pure function, no React -- call it from useMemo. d3-force seeds initial
 * positions deterministically (phyllotaxis spiral) and uses its own internal
 * PRNG for jiggle, so the same input always yields the same layout.
 */
export function runLayout(
  nodes: GraphNodeInput[],
  edges: GraphEdge[],
  width: number,
  height: number,
): { nodes: PositionedNode[]; edges: PositionedEdge[] } {
  const simNodes: SimNode[] = nodes.map((n) => ({ ...n }));
  const simLinks: SimLink[] = edges.map((e) => ({
    source: e.source,
    target: e.target,
  }));

  const simulation = forceSimulation(simNodes)
    .force(
      "link",
      forceLink<SimNode, SimLink>(simLinks)
        .id((d) => d.serviceId)
        .distance(190)
        .strength(0.45),
    )
    .force("charge", forceManyBody().strength(-1400))
    .force(
      "collide",
      forceCollide<SimNode>().radius((d) => radiusFor(d.criticality) + 58).strength(1),
    )
    .force("center", forceCenter(width / 2, height / 2))
    .stop();

  for (let i = 0; i < 500; i += 1) simulation.tick();

  const padding = 72;
  const positioned: PositionedNode[] = simNodes.map((n) => ({
    serviceId: n.serviceId,
    displayName: n.displayName,
    status: n.status,
    anomalyScore: n.anomalyScore,
    lastAction: n.lastAction,
    layer: n.layer,
    team: n.team,
    runtime: n.runtime,
    version: n.version,
    criticality: n.criticality,
    // Clamp so nodes/labels near the edge are not clipped.
    x: Math.max(padding, Math.min(width - padding, n.x ?? width / 2)),
    y: Math.max(padding, Math.min(height - padding, n.y ?? height / 2)),
  }));

  // Final pass: resolve any remaining overlaps after clamping (keeps "balls" apart).
  for (let iter = 0; iter < 6; iter += 1) {
    for (let i = 0; i < positioned.length; i += 1) {
      for (let j = i + 1; j < positioned.length; j += 1) {
        const a = positioned[i];
        const b = positioned[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        let dist = Math.hypot(dx, dy);
        if (dist === 0) {
          dx = (i % 2 === 0 ? 1 : -1) * 0.1;
          dy = (j % 2 === 0 ? -1 : 1) * 0.1;
          dist = Math.hypot(dx, dy);
        }
        const minDist = radiusFor(a.criticality) + radiusFor(b.criticality) + 72;
        if (dist < minDist) {
          const push = (minDist - dist) / 2;
          const ux = dx / dist;
          const uy = dy / dist;
          a.x -= ux * push;
          a.y -= uy * push;
          b.x += ux * push;
          b.y += uy * push;
          a.x = Math.max(padding, Math.min(width - padding, a.x));
          a.y = Math.max(padding, Math.min(height - padding, a.y));
          b.x = Math.max(padding, Math.min(width - padding, b.x));
          b.y = Math.max(padding, Math.min(height - padding, b.y));
        }
      }
    }
  }

  const byId = new Map(positioned.map((n) => [n.serviceId, n]));

  const positionedEdges: PositionedEdge[] = edges.flatMap((e) => {
    const source = byId.get(e.source);
    const target = byId.get(e.target);
    if (!source || !target) return [];
    return [
      {
        source,
        target,
        downstreamCritical: target.status === "critical",
        latencyMs: e.latencyMs,
      },
    ];
  });

  return { nodes: positioned, edges: positionedEdges };
}
