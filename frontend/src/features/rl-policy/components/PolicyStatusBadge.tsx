/**
 * PolicyStatusBadge.tsx
 * Displays the current RL policy status (LIVE, SHADOW_MODE, DEGRADED)
 * Matches the style of shared/components/SeverityBadge.tsx
 */
import { Badge } from "@/components/ui/badge";
import { Activity, Eye, AlertTriangle } from "lucide-react";

interface PolicyStatusBadgeProps {
  status: "LIVE" | "SHADOW_MODE" | "DEGRADED";
}

export function PolicyStatusBadge({ status }: PolicyStatusBadgeProps) {
  const config = {
    LIVE: {
      label: "LIVE",
      variant: "default" as const,
      icon: Activity,
      color: "bg-green-500/10 text-green-700 border-green-500/20",
    },
    SHADOW_MODE: {
      label: "SHADOW",
      variant: "secondary" as const,
      icon: Eye,
      color: "bg-yellow-500/10 text-yellow-700 border-yellow-500/20",
    },
    DEGRADED: {
      label: "DEGRADED",
      variant: "destructive" as const,
      icon: AlertTriangle,
      color: "bg-red-500/10 text-red-700 border-red-500/20",
    },
  };

  const { label, icon: Icon, color } = config[status];

  return (
    <Badge variant="outline" className={`${color} flex items-center gap-1.5`}>
      <Icon className="h-3 w-3" />
      {label}
    </Badge>
  );
}