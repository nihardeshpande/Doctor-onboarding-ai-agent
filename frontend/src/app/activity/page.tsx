"use client";

import { useCallback, useEffect, useState } from "react";
import { api, type ActivityEvent } from "@/lib/api";
import { ActivityFeed } from "@/components/activity-feed";
import { EmptyState, ErrorState, LoadingBlock, PageHeader } from "@/components/ui";

export default function ActivityPage() {
  const [events, setEvents] = useState<ActivityEvent[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [channel, setChannel] = useState<"all" | "email" | "voice">("all");

  const load = useCallback(() => {
    setError(null);
    api.activity()
      .then(setEvents)
      .catch((e: Error) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  const visible = (events ?? []).filter(
    (e) => channel === "all" || e.channel === channel,
  );

  return (
    <div className="rise space-y-6">
      <PageHeader
        title="Activity"
        lead="Every invitation, call, and outcome, newest first."
        aside={
          <div className="flex gap-1 rounded-full border border-rule bg-white p-1 text-sm">
            {(["all", "email", "voice"] as const).map((c) => (
              <button
                key={c}
                onClick={() => setChannel(c)}
                aria-pressed={channel === c}
                className={`rounded-full px-3 py-1.5 font-medium capitalize transition-colors ${
                  channel === c ? "bg-ink text-paper" : "text-ink-soft hover:text-ink"
                }`}
              >
                {c === "all" ? "All" : c === "email" ? "Email" : "Calls"}
              </button>
            ))}
          </div>
        }
      />

      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : events === null ? (
        <LoadingBlock rows={6} />
      ) : events.length === 0 ? (
        <EmptyState
          title="Nothing has happened yet"
          hint="Invitations and calls appear here as soon as they are sent or placed."
        />
      ) : (
        <ActivityFeed
          events={visible}
          emptyHint={`No ${channel === "voice" ? "calls" : "emails"} recorded yet.`}
        />
      )}
    </div>
  );
}
