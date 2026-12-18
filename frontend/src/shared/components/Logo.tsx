import { cn } from "@/lib/utils";

const LOGO_DARK = "/brand/SHARPlogo/sharp-night.png";

export function Wordmark({ className }: { className?: string }) {
  return (
    <span className={cn("font-sans leading-none font-semibold tracking-tight", className)}>
      SHARP
    </span>
  );
}

/** Shared brand mark (dark logo, used everywhere). */
export function LogoMark({ className, hidden }: { className?: string; hidden?: boolean }) {
  return (
    <img
      src={LOGO_DARK}
      alt={hidden ? "" : "SHARP"}
      aria-hidden={hidden || undefined}
      className={cn("object-contain", className)}
      draggable={false}
    />
  );
}

const BADGE_SIZE: Record<"sm" | "md", string> = { sm: "size-7", md: "size-8" };
const WORDMARK_TEXT: Record<"sm" | "md", string> = { sm: "text-base", md: "text-lg" };

interface LogoProps {
  /** "mark" for the collapsed sidebar; "full" (icon + wordmark) everywhere else. */
  variant?: "full" | "mark";
  size?: "sm" | "md";
  className?: string;
}

export function Logo({ variant = "full", size = "md", className }: LogoProps) {
  const badgeOnly = variant === "mark";

  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <span className={cn("flex shrink-0 items-center justify-center", BADGE_SIZE[size])}>
        <LogoMark className="size-full" hidden={!badgeOnly} />
      </span>
      {!badgeOnly && <Wordmark className={WORDMARK_TEXT[size]} />}
    </span>
  );
}
