/**
 * PromotionCriteriaChecklist.tsx
 * Displays the 5 strict criteria required to graduate from Shadow Mode to LIVE (§7.3).
 */
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CheckCircle2, XCircle, GraduationCap } from "lucide-react";

interface Criteria {
  label: string;
  passed: boolean;
  detail: string;
}

interface PromotionCriteriaChecklistProps {
  criteria: {
    offline_win_rate: number;
    offline_threshold: number;
    offline_passed: boolean;
    shadow_win_rate: number;
    shadow_threshold: number;
    shadow_passed: boolean;
    zero_catastrophes: boolean;
    stable_policy: boolean;
    manual_review_approved: boolean;
  };
}

export function PromotionCriteriaChecklist({ criteria }: PromotionCriteriaChecklistProps) {
  const items: Criteria[] = [
    {
      label: "Offline Win Rate",
      passed: criteria.offline_passed,
      detail: `${(criteria.offline_win_rate * 100).toFixed(1)}% / ${(criteria.offline_threshold * 100).toFixed(0)}%`,
    },
    {
      label: "Shadow Win Rate (7 days)",
      passed: criteria.shadow_passed,
      detail: `${(criteria.shadow_win_rate * 100).toFixed(1)}% / ${(criteria.shadow_threshold * 100).toFixed(0)}%`,
    },
    {
      label: "Zero Catastrophic Outcomes",
      passed: criteria.zero_catastrophes,
      detail: criteria.zero_catastrophes ? "No critical failures" : "Failures detected",
    },
    {
      label: "Stable Policy (Low Variance)",
      passed: criteria.stable_policy,
      detail: criteria.stable_policy ? "Q-values converged" : "High variance detected",
    },
    {
      label: "Manual Researcher Approval",
      passed: criteria.manual_review_approved,
      detail: criteria.manual_review_approved ? "Signed off" : "Pending review",
    },
  ];

  const allPassed = items.every((i) => i.passed);

  return (
    <Card className={allPassed ? "border-green-500/50" : ""}>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <GraduationCap className={`h-4 w-4 ${allPassed ? "text-green-600" : "text-muted-foreground"}`} />
          Promotion Criteria (Component 3 §7.3)
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {items.map((item) => (
          <div key={item.label} className="flex items-start gap-3">
            {item.passed ? (
              <CheckCircle2 className="h-4 w-4 text-green-600 mt-0.5 flex-shrink-0" />
            ) : (
              <XCircle className="h-4 w-4 text-red-600 mt-0.5 flex-shrink-0" />
            )}
            <div className="flex-1 min-w-0">
              <p className={`text-xs font-medium ${item.passed ? "text-foreground" : "text-red-600"}`}>
                {item.label}
              </p>
              <p className="text-[10px] text-muted-foreground font-mono">{item.detail}</p>
            </div>
          </div>
        ))}
        <div className="pt-2 mt-2 border-t border-border/60">
          <p className="text-[11px] text-center font-medium">
            {allPassed ? (
              <span className="text-green-600">✅ Ready for LIVE Promotion</span>
            ) : (
              <span className="text-muted-foreground">⏳ Remaining in SHADOW_MODE</span>
            )}
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
