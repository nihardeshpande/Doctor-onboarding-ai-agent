"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, type ActivityEvent, type Stats } from "@/lib/api";
import { ActivityFeed } from "@/components/activity-feed";
import {
  EmptyState,
  ErrorState,
  LoadingBlock,
  PageHeader,
  SectionTitle,
  Skeleton,
} from "@/components/ui";

export default function OverviewPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [activity, setActivity] = useState<ActivityEvent[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    setStats(null);
    setActivity(null);
    Promise.all([api.stats(), api.activity()])
      .then(([s, a]) => {
        setStats(s);
        setActivity(a);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  return (
    <div className="rise space-y-10">
      <PageHeader
        title="Overview"
        lead="Who has been invited, who has registered, and what the follow-up calls found."
        aside={
          stats && stats.active_outreach > 0 ? (
            <span className="inline-flex items-center gap-2 rounded-full border border-rule bg-white px-3 py-1.5 text-sm text-ink-soft">
              <span className="live-dot" />
              {stats.active_outreach} run{stats.active_outreach === 1 ? "" : "s"} in progress
            </span>
          ) : null
        }
      />

      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : (
        <>
          <section aria-label="Key figures" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {stats === null ? (
              <>
                <Skeleton className="h-36" />
                <Skeleton className="h-36" />
                <Skeleton className="h-36" />
              </>
            ) : stats.total_doctors === 0 ? (
              <EmptyState
                title="No doctors yet"
                hint="Add your first doctor to start inviting and tracking registrations."
                action={
                  <Link
                    href="/doctors"
                    className="inline-flex rounded-md bg-oxblood px-4 py-2 text-sm font-medium text-paper hover:bg-oxblood-deep"
                  >
                    Add a doctor
                  </Link>
                }
              />
            ) : (
              <StatRig stats={stats} />
            )}
          </section>

          <section aria-label="Recent activity">
            <SectionTitle
              aside={
                <Link href="/activity" className="text-sm text-ink-soft hover:text-ink">
                  Full activity
                </Link>
              }
            >
              Recent activity
            </SectionTitle>
            {activity === null ? (
              <LoadingBlock rows={4} />
            ) : (
              <ActivityFeed
                events={activity.slice(0, 6)}
                emptyHint="Nothing sent yet. Invitations and calls will appear here."
              />
            )}
          </section>
        </>
      )}
    </div>
  );
}

function StatRig({ stats }: { stats: Stats }) {
  const registeredShare =
    stats.total_doctors === 0 ? 0 : stats.registered_doctors / stats.total_doctors;
  const pct = Math.round(registeredShare * 100);

  return (
    <div className="col-span-full overflow-hidden rounded-lg border border-rule bg-white">
      <div className="grid gap-px bg-rule sm:grid-cols-2">
        {/* The headline: registration is the outcome that matters. */}
        <div className="bg-white p-6 sm:p-8">
          <p className="text-sm text-ink-soft">
            Registered of {stats.total_doctors} doctor{stats.total_doctors === 1 ? "" : "s"}
          </p>
          <p className="mt-2 font-serif text-7xl font-medium tracking-tight text-ink">
            {pct}
            <span className="ml-1 font-serif text-3xl italic text-ink-soft">%</span>
          </p>
          <div
            className="mt-5 h-2.5 w-full overflow-hidden rounded-full bg-paper-sunk"
            role="img"
            aria-label={`${stats.registered_doctors} of ${stats.total_doctors} doctors registered`}
          >
            <div
              className="h-full rounded-full bg-signal-jade transition-[width] duration-700"
              style={{ width: `${pct}%` }}
            />
          </div>
          <dl className="mt-5 flex flex-wrap gap-x-6 gap-y-2 text-sm">
            <div className="flex items-center gap-2">
              <span aria-hidden className="h-2 w-2 rounded-full bg-signal-jade" />
              <dt className="text-ink-soft">Registered</dt>
              <dd className="font-medium text-ink">{stats.registered_doctors}</dd>
            </div>
            <div className="flex items-center gap-2">
              <span aria-hidden className="h-2 w-2 rounded-full bg-signal-amber" />
              <dt className="text-ink-soft">Awaiting</dt>
              <dd className="font-medium text-ink">{stats.awaiting_registration}</dd>
            </div>
          </dl>
        </div>

        <dl className="grid grid-cols-3 gap-px bg-rule sm:grid-cols-1">
          <Channel
            label="Emails delivered"
            value={stats.emails_sent}
            note="invitations sent"
            href="/activity"
          />
          <Channel
            label="Calls completed"
            value={stats.calls_completed}
            note="with a recorded outcome"
            href="/activity"
          />
          <Channel
            label="Runs in progress"
            value={stats.active_outreach}
            note="outreach not yet finished"
            href="/outreach"
            live={stats.active_outreach > 0}
          />
        </dl>
      </div>
    </div>
  );
}

function Channel({
  label,
  value,
  note,
  href,
  live,
}: {
  label: string;
  value: number;
  note: string;
  href: string;
  live?: boolean;
}) {
  return (
    <Link
      href={href}
      className="group flex items-baseline justify-between gap-3 bg-white px-5 py-4 transition-colors hover:bg-paper-sunk/60"
    >
      <div>
        <dt className="flex items-center gap-1.5 text-sm text-ink-soft">
          {live ? <span className="live-dot" aria-hidden /> : null}
          {label}
        </dt>
        <dd className="text-xs text-ink-faint">{note}</dd>
      </div>
      <span className="font-serif text-4xl font-medium tabular-nums text-ink">
        {value}
      </span>
    </Link>
  );
}
