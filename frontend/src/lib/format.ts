export function timeAgo(iso: string): string {
  const then = new Date(iso).getTime();
  const diff = Math.max(0, Date.now() - then);
  const min = Math.floor(diff / 60_000);
  if (min < 1) return "just now";
  if (min < 60) return `${min}m ago`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}h ago`;
  const day = Math.floor(hr / 24);
  if (day < 30) return `${day}d ago`;
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function fullTime(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

// Stage names from the LangGraph workflow and the webhook, in clinical language.
const STAGE_LABELS: Record<string, string> = {
  started: "Started",
  load_doctor: "Loading record",
  check_eligibility: "Checking eligibility",
  send_email: "Sending invitation",
  check_registration: "Checking registration",
  prepare_call: "Preparing call",
  initiate_call: "Calling",
  process_result: "Awaiting call result",
  update_status: "Saving outcome",
  email_sent: "Invitation sent",
  call_initiated: "Call placed",
  call_completed: "Call completed",
  completed: "Completed",
  stopped_opted_out: "Stopped — opted out",
  error: "Error",
};

export function stageLabel(stage: string): string {
  return (
    STAGE_LABELS[stage] ??
    stage.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase())
  );
}

const OUTCOME_LABELS: Record<string, string> = {
  registered: "Registered",
  callback_requested: "Callback requested",
  not_interested: "Not interested",
  opted_out: "Opted out",
  no_answer: "No answer",
  voicemail: "Voicemail",
  completed: "Completed",
  failed: "Failed",
};

export function outcomeLabel(outcome: string | null): string | null {
  if (!outcome) return null;
  return (
    OUTCOME_LABELS[outcome] ??
    outcome.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase())
  );
}

export type Tone = "jade" | "amber" | "slate" | "oxblood";

export function stageTone(stage: string, status?: string): Tone {
  if (stage === "stopped_opted_out" || status === "stopped") return "slate";
  if (stage === "error" || status === "failed") return "oxblood";
  if (stage === "completed" || status === "completed") return "jade";
  return "amber";
}

export function initals(name: string): string {
  const parts = name.replace(/^dr\.?\s*/i, "").trim().split(/\s+/);
  return ((parts[0]?.[0] ?? "") + (parts[1]?.[0] ?? "")).toUpperCase() || "?";
}
