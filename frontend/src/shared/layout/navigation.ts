import {
  Activity,
  AlertTriangle,
  Bell,
  Bot,
  Brain,
  Cpu,
  Eye,
  UserCheck,
  Building2,
  GitBranch,
  GitCompareArrows,
  ScrollText,
  LayoutDashboard,
  ListTree,
  Server,
  Settings,
  Sliders,
  Zap,
  Gavel,
  FlaskConical,
} from "lucide-react";

export interface NavItem {
  label: string;
  to: string;
  icon: typeof LayoutDashboard;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
  subgroups?: NavSubgroup[];
}

export interface NavSubgroup {
  label: string;
  items: NavItem[];
}

export const navGroups: NavGroup[] = [
  {
    label: "Monitor",
    items: [
      { label: "Dashboard", to: "/dashboard", icon: LayoutDashboard },
      { label: "Services", to: "/services", icon: Server },
    ],
  },
  {
    label: "Decision Engine",
    items: [
      { label: "Overview", to: "/decision-engine", icon: LayoutDashboard },
    ],
    subgroups: [
      {
        label: "- Decision Lifecycle",
        items: [
          { to: "/anomalies", label: "Anomalies", icon: AlertTriangle },
          { label: "Decisions", to: "/decisions", icon: Zap },
          { label: "Executions", to: "/executions", icon: Cpu },
          { label: "Escalations", to: "/escalations", icon: UserCheck },
        ],
      },
      {
        label: "- Controls & Review",
        items: [
          {
            label: "Dependency graph",
            to: "/dependency-graph",
            icon: GitBranch,
          },
          { label: "Shadow mode", to: "/shadow", icon: Eye },
          { label: "Rules", to: "/rules", icon: Sliders },
        ],
      },
      {
        label: "- Adaptive Learning",
        items: [
          { label: "RL Policy", to: "/rl-policy", icon: Brain },
          { label: "Arbitration", to: "/arbitration", icon: Gavel },
          { label: "Shadow Training", to: "/shadow-training", icon: Eye },
          { label: "Ablation studies", to: "/ablation", icon: FlaskConical },
        ],
      },
    ],
  },
  {
    label: "Operations",
    items: [
      { label: "Incidents", to: "/incidents", icon: Activity },
      { label: "Logs", to: "/logs", icon: ScrollText },
      { label: "Notifications", to: "/notifications", icon: Bell },
      { label: "Models", to: "/models", icon: ListTree },
      {
        label: "Model lifecycle",
        to: "/model-lifecycle",
        icon: GitCompareArrows,
      },
    ],
  },
  {
    label: "Assistant",
    items: [
      { label: "Copilot", to: "/copilot", icon: Bot },
      { label: "Post-mortems", to: "/post-mortems", icon: ScrollText },
    ],
  },
  {
    label: "Administration",
    items: [
      { label: "Organization", to: "/organization", icon: Building2 },
      { label: "Settings", to: "/settings", icon: Settings },
    ],
  },
];
