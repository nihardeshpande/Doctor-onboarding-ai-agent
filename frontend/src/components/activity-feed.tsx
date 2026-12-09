import Link from "next/link";
import type { ActivityEvent } from "@/lib/api";
import { outcomeLabel, stageLabel, stageTone } from "@/lib/format";
import { Badge } from "@/components/ui";

function describe(event: ActivityEvent): { title: string; detail: string | null } {
  if (event.channel === "voice") {
    if (event.outcome) {
      return {
        title: `Call finished: ${outcomeLabel(event.outcome)}`,
        detail: event.error_message,
      };
    }
    return { title: "Call placed", detail: event.error_message };
  }
  return event.status === "sent"
    ? { title: "Invitation sent", detail: null }
    : { title: "Invitation failed", detail: event.error_message };
}

export function ActivityFeed({
  events,
  showDoctor = true,
  emptyHint,
}: {
  events: ActivityEvent[];
  showDoctor?: boolean;
  emptyHint?: React.ReactNode;
}) {
  if (events.length === 0) {
    return (
      <p className="rounded-lg border border-dashed border-rule px-5 py-8 text-center text-sm text-ink-soft">
        {emptyHint ?? "No communication yet."}
      </p>
    );
  }

  return (
    <ol className="divide-y divide-rule rounded-lg border border-rule bg-white">
      {events.map((event) => {
        const { title, detail } = describe(event);
        const when = new Date(event.created_at).toLocaleString(undefined, {
          month: "short",
          day: "numeric",
          hour: "numeric",
          minute: "2-digit",
        });
        return (
          <li key={event.id} className="flex items-start gap-3 px-4 py-3.5 sm:px-5">
            <span
              aria-hidden
              className={`mt-2 h-2 w-2 shrink-0 rounded-full ${
                event.channel === "voice" ? "bg-signal-jade" : "bg-signal-amber"
              }`}
            />
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                {showDoctor ? (
                  <Link
                    href={`/doctors/${event.doctor_id}`}
                    className="font-medium text-ink underline-offset-2 hover:underline"
                  >
                    {event.doctor_name}
                  </Link>
                ) : (
                  <span className="font-medium text-ink">{event.doctor_name}</span>
                )}
                <span className="text-sm text-ink-soft">{title}</span>
              </div>
              {detail ? (
                <p className="mt-0.5 truncate text-xs text-ink-soft" title={detail}>
                  {detail}
                </p>
              ) : null}
            </div>
            <div className="flex shrink-0 flex-col items-end gap-1">
              <Badge tone={stageTone(event.current_stage)}>
                {stageLabel(event.current_stage)}
              </Badge>
              <time className="text-xs text-ink-faint" dateTime={event.created_at}>
                {when}
              </time>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
