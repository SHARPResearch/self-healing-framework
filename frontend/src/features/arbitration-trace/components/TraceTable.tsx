/**
 * TraceTable.tsx
 * Displays the detailed history of arbitration decisions.
 */
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Brain, Scale } from "lucide-react";
import type { ArbitrationTrace } from "../data/useArbitrationTraces";

interface TraceTableProps {
  traces: ArbitrationTrace[];
  onRowClick: (trace: ArbitrationTrace) => void; // <-- Added this
}

export function TraceTable({ traces, onRowClick }: TraceTableProps) { // <-- Added onRowClick here
  return (
    <div className="rounded-xl border border-border/60 overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[180px]">Time</TableHead>
            <TableHead>Rule Engine</TableHead>
            <TableHead>RL Engine</TableHead>
            <TableHead>Winner</TableHead>
            <TableHead>Reasoning Trace</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {traces.map((trace) => (
            <TableRow key={trace.decision_id} className="cursor-pointer hover:bg-accent/50" onClick={() => onRowClick(trace)}>
              <TableCell className="font-mono text-[11px]">
                {new Date(trace.timestamp).toLocaleTimeString()}
              </TableCell>
              <TableCell>
                <div className="flex flex-col">
                  <span className="text-xs font-medium">{trace.rule_recommendation.action}</span>
                  <span className="text-[10px] text-muted-foreground">
                    conf: {trace.rule_recommendation.confidence.toFixed(2)}
                  </span>
                </div>
              </TableCell>
              <TableCell>
                <div className="flex flex-col">
                  <span className="text-xs font-medium">{trace.rl_recommendation.action}</span>
                  <span className="text-[10px] text-muted-foreground">
                    conf: {trace.rl_recommendation.confidence.toFixed(2)}
                  </span>
                </div>
              </TableCell>
              <TableCell>
                {trace.arbitration.winning_engine === "RL_ENGINE" ? (
                  <Badge variant="secondary" className="bg-purple-500/10 text-purple-700 border-purple-500/20 flex items-center gap-1 w-fit">
                    <Brain className="h-3 w-3" /> RL
                  </Badge>
                ) : (
                  <Badge variant="outline" className="bg-orange-500/10 text-orange-700 border-orange-500/20 flex items-center gap-1 w-fit">
                    <Scale className="h-3 w-3" /> Rule
                  </Badge>
                )}
              </TableCell>
              <TableCell className="text-[11px] text-muted-foreground max-w-[300px] truncate">
                {trace.arbitration.reason}
              </TableCell>
            </TableRow>
          ))}
          {traces.length === 0 && (
            <TableRow>
              <TableCell colSpan={5} className="text-center py-8 text-muted-foreground">
                No arbitration decisions recorded yet.
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  );
}