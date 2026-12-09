"use client";

import type { ReactNode } from "react";
import type { Tone } from "@/lib/format";

const TONE_CLASSES: Record<Tone, string> = {
  jade: "bg-signal-jade-soft text-signal-jade",
  amber: "bg-signal-amber-soft text-signal-amber",
  slate: "bg-signal-slate-soft text-signal-slate",
  oxblood: "bg-oxblood/10 text-oxblood",
};

export function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${TONE_CLASSES[tone]}`}
    >
      {children}
    </span>
  );
}

export function PageHeader({
  title,
  lead,
  aside,
}: {
  title: string;
  lead?: string;
  aside?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4 border-b border-rule pb-5">
      <div>
        <h1 className="font-serif text-4xl font-medium tracking-tight text-ink sm:text-5xl">
          {title}
        </h1>
        {lead ? <p className="mt-2 max-w-xl text-sm text-ink-soft">{lead}</p> : null}
      </div>
      {aside}
    </header>
  );
}

export function SectionTitle({ children, aside }: { children: ReactNode; aside?: ReactNode }) {
  return (
    <div className="mb-4 flex items-baseline justify-between gap-4">
      <h2 className="font-serif text-xl font-medium text-ink">{children}</h2>
      {aside}
    </div>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-lg border border-rule bg-white ${className}`}>{children}</div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded bg-paper-sunk ${className}`} aria-hidden />;
}

export function LoadingBlock({ rows = 3 }: { rows?: number }) {
  return (
    <Card className="divide-y divide-rule">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="flex items-center gap-4 px-5 py-4">
          <Skeleton className="h-9 w-9 rounded-full" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-3 w-1/3" />
            <Skeleton className="h-3 w-1/4" />
          </div>
          <Skeleton className="h-5 w-20 rounded-full" />
        </div>
      ))}
    </Card>
  );
}

export function EmptyState({
  title,
  hint,
  action,
}: {
  title: string;
  hint: string;
  action?: ReactNode;
}) {
  return (
    <Card className="px-6 py-14 text-center">
      <p className="font-serif text-lg text-ink">{title}</p>
      <p className="mx-auto mt-1 max-w-sm text-sm text-ink-soft">{hint}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </Card>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <Card className="border-oxblood/25 bg-oxblood/[0.04] px-6 py-8">
      <p className="font-medium text-oxblood">That didn’t load</p>
      <p className="mt-1 text-sm text-ink-soft">{message}</p>
      {onRetry ? (
        <button
          onClick={onRetry}
          className="mt-4 rounded-md border border-oxblood/30 px-3 py-1.5 text-sm font-medium text-oxblood transition-colors hover:bg-oxblood/10"
        >
          Try again
        </button>
      ) : null}
    </Card>
  );
}

type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "quiet" | "danger";
  busy?: boolean;
};

export function Button({ variant = "primary", busy, children, className = "", ...rest }: ButtonProps) {
  const styles = {
    primary:
      "bg-oxblood text-paper hover:bg-oxblood-deep disabled:hover:bg-oxblood",
    quiet:
      "border border-rule bg-white text-ink hover:bg-paper-sunk disabled:hover:bg-white",
    danger: "border border-oxblood/30 text-oxblood hover:bg-oxblood/10",
  }[variant];
  return (
    <button
      {...rest}
      disabled={rest.disabled || busy}
      className={`inline-flex items-center justify-center gap-2 rounded-md px-3.5 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-55 ${styles} ${className}`}
    >
      {busy ? (
        <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" />
      ) : null}
      {children}
    </button>
  );
}

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium text-ink-soft">{label}</span>
      {children}
      {hint ? <span className="mt-1 block text-xs text-ink-faint">{hint}</span> : null}
    </label>
  );
}

export const inputClass =
  "w-full rounded-md border border-rule bg-white px-3 py-2 text-sm text-ink placeholder:text-ink-faint focus:border-oxblood/50 focus:outline-none";
