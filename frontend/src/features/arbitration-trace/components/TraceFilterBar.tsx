/**
 * TraceFilterBar.tsx
 * Allows filtering the trace table by winning engine.
 */
import { Button } from "@/components/ui/button";
import { Filter, Brain, Scale, List } from "lucide-react";

interface TraceFilterBarProps {
  filter: "all" | "rl" | "rule";
  onFilterChange: (filter: "all" | "rl" | "rule") => void;
}

export function TraceFilterBar({ filter, onFilterChange }: TraceFilterBarProps) {
  return (
    <div className="flex items-center gap-2">
      <Filter className="h-4 w-4 text-muted-foreground" />
      <Button
        variant={filter === "all" ? "default" : "outline"}
        size="sm"
        onClick={() => onFilterChange("all")}
        className="flex items-center gap-1.5"
      >
        <List className="h-3 w-3" /> All
      </Button>
      <Button
        variant={filter === "rl" ? "default" : "outline"}
        size="sm"
        onClick={() => onFilterChange("rl")}
        className="flex items-center gap-1.5"
      >
        <Brain className="h-3 w-3" /> RL Wins
      </Button>
      <Button
        variant={filter === "rule" ? "default" : "outline"}
        size="sm"
        onClick={() => onFilterChange("rule")}
        className="flex items-center gap-1.5"
      >
        <Scale className="h-3 w-3" /> Rule Wins
      </Button>
    </div>
  );
}