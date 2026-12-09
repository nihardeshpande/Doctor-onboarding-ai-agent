"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  api,
  ApiError,
  readStoredOutreach,
  type Doctor,
  type Outreach,
} from "@/lib/api";
import { fullTime, outcomeLabel, stageLabel, stageTone } from "@/lib/format";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  inputClass,
  PageHeader,
  SectionTitle,
} from "@/components/ui";

const POLL_MS = 1200;
const TERMINAL = ["completed", "failed", "stopped"];

export default function OutreachPage() {
  const [doctors, setDoctors] = useState<Doctor[] | null>(null);
  const [selected, setSelected] = useState("");
  const [run, setRun] = useState<Outreach | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ tone: "ok" | "error"; text: string } | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadDoctors = useCallback(() => {
    setLoadError(null);
    api.doctors()
      .then(setDoctors)
      .catch((e: Error) => setLoadError(e.message));
  }, []);

  useEffect(loadDoctors, [loadDoctors]);

  // Resume showing the last run started from this browser, and poll it until it
  // reaches a terminal stage so the current step updates live.
  useEffect(() => {
    if (!selected) {
      setRun(null);
      return;
    }
    const stored = readStoredOutreach(selected);
    if (stored) api.outreach(stored).then(setRun).catch(() => setRun(null));
    else setRun(null);
  }, [selected]);

  useEffect(() => {
    if (!run || TERMINAL.includes(run.status)) return;
    pollRef.current = setTimeout(() => {
      api.outreach(run.id)
        .then(setRun)
        .catch(() => {
          /* keep the last known stage; the next attempt may succeed */
        });
    }, POLL_MS);
    return () => {
      if (pollRef.current) clearTimeout(pollRef.current);
    };
  }, [run]);

  async function start() {
    if (!selected) return;
    setBusy(true);
    setMessage(null);
    try {
      const created = await api.startOutreach(selected);
      setRun(created);
      setMessage(
        created.status === "completed"
          ? { tone: "ok", text: "Workflow finished — the doctor’s path is recorded below." }
          : { tone: "ok", text: "Workflow started." },
      );
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setMessage({
          tone: "error",
          text: "This doctor already has an active run. Wait for it to finish before starting another.",
        });
        const stored = readStoredOutreach(selected);
        if (stored) setRun(await api.outreach(stored).catch(() => null));
      } else {
        setMessage({ tone: "error", text: (e as Error).message });
      }
    } finally {
      setBusy(false);
    }
  }

  const doctor = doctors?.find((d) => d.id === selected) ?? null;

  return (
    <div className="rise space-y-8">
      <PageHeader
        title="Outreach"
        lead="Pick a doctor and run the onboarding workflow. The stage updates as it moves."
      />

      <Card className="p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <label className="flex-1">
            <span className="mb-1 block text-xs font-medium text-ink-soft">Doctor</span>
            <select
              value={selected}
              onChange={(e) => {
                setSelected(e.target.value);
                setMessage(null);
              }}
              className={inputClass}
            >
              <option value="">Choose a doctor…</option>
              {(doctors ?? []).map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} — {d.registration_status === "registered" ? "registered" : "awaiting"}
                  {d.opted_out ? " (opted out)" : ""}
                </option>
              ))}
            </select>
          </label>
          <Button onClick={start} disabled={!selected || busy} busy={busy}>
            Start onboarding
          </Button>
        </div>

        {doctor ? (
          <p className="mt-3 text-sm text-ink-soft">
            {doctor.name} ·{" "}
            <a href={`mailto:${doctor.email}`} className="text-ink hover:underline">
              {doctor.email}
            </a>{" "}
            · {doctor.phone ?? "no phone on file"} ·{" "}
            <Link href={`/doctors/${doctor.id}`} className="text-ink hover:underline">
              open record
            </Link>
          </p>
        ) : null}

        {message ? (
          <p
            role="status"
            className={`mt-4 rounded-md px-3.5 py-2.5 text-sm ${
              message.tone === "ok"
                ? "bg-signal-jade-soft text-signal-jade"
                : "bg-oxblood/10 text-oxblood"
            }`}
          >
            {message.text}
          </p>
        ) : null}
      </Card>

      {loadError ? <ErrorState message={loadError} onRetry={loadDoctors} /> : null}

      {doctors && doctors.length === 0 ? (
        <EmptyState
          title="No doctors to run"
          hint="Add a doctor first, then come back to start their onboarding."
          action={
            <Link
              href="/doctors"
              className="inline-flex rounded-md bg-oxblood px-4 py-2 text-sm font-medium text-paper hover:bg-oxblood-deep"
            >
              Add a doctor
            </Link>
          }
        />
      ) : null}

      {run ? (
        <section aria-label="Current run">
          <SectionTitle
            aside={
              TERMINAL.includes(run.status) ? null : (
                <span className="inline-flex items-center gap-2 text-sm text-ink-soft">
                  <span className="live-dot" /> live
                </span>
              )
            }
          >
            Current run
          </SectionTitle>
          <RunPanel run={run} />
        </section>
      ) : null}
    </div>
  );
}

const STAGES = [
  { key: "load_doctor", label: "Load record" },
  { key: "check_eligibility", label: "Check eligibility" },
  { key: "send_email", label: "Send invitation" },
  { key: "check_registration", label: "Check registration" },
  { key: "prepare_call", label: "Prepare call" },
  { key: "initiate_call", label: "Place call" },
  { key: "process_result", label: "Await result" },
  { key: "update_status", label: "Save outcome" },
  { key: "completed", label: "Completed" },
];

function rank(stage: string): number {
  const index = STAGES.findIndex((s) => s.key === stage);
  if (index !== -1) return index;
  if (stage === "email_sent") return 3;
  return 0;
}

function RunPanel({ run }: { run: Outreach }) {
  const current = rank(run.current_stage);
  const stopped = run.status === "stopped";
  const failed = run.status === "failed";
  const finished = run.status === "completed";

  return (
    <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
      <Card className="p-5">
        <ol className="space-y-0">
          {STAGES.map((stage, i) => {
            const done = i < current || finished;
            const active = i === current && !finished && !stopped && !failed;
            const last = i === STAGES.length - 1;
            return (
              <li key={stage.key} className="flex gap-3">
                <div className="flex flex-col items-center">
                  <span
                    className={`grid h-6 w-6 shrink-0 place-items-center rounded-full text-[11px] font-medium ${
                      done || finished
                        ? "bg-signal-jade text-paper"
                        : active
                          ? "bg-signal-amber text-paper"
                          : "border border-rule bg-white text-ink-faint"
                    }`}
                  >
                    {done || finished ? "✓" : i + 1}
                  </span>
                  {!last ? (
                    <span
                      className={`my-0.5 w-px flex-1 ${done || finished ? "bg-signal-jade" : "bg-rule"}`}
                    />
                  ) : null}
                </div>
                <div className={`pb-4 ${last ? "pb-0" : ""}`}>
                  <p
                    className={`text-sm ${
                      active ? "font-medium text-ink" : done || finished ? "text-ink" : "text-ink-faint"
                    }`}
                  >
                    {stage.label}
                    {active ? <span className="ml-2 text-xs text-signal-amber">current</span> : null}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      </Card>

      <div className="space-y-4">
        <Card className="p-5 text-sm">
          <div className="flex items-center justify-between">
            <span className="text-ink-soft">Status</span>
            <Badge tone={stageTone(run.current_stage, run.status)}>
              {stageLabel(run.current_stage)}
            </Badge>
          </div>
          <dl className="mt-4 space-y-3">
            <Fact label="Email" value={capitalize(run.email_status)} />
            <Fact
              label="Call"
              value={
                run.call_outcome
                  ? (outcomeLabel(run.call_outcome) ?? run.call_outcome)
                  : capitalize(run.call_status)
              }
            />
            <Fact label="Started" value={fullTime(run.created_at)} />
            <Fact
              label="Finished"
              value={run.completed_at ? fullTime(run.completed_at) : "In progress"}
            />
          </dl>
          {run.errors.length > 0 ? (
            <div className="mt-4 rounded-md bg-oxblood/[0.06] p-3">
              <p className="text-xs font-medium text-oxblood">Errors</p>
              <ul className="mt-1 space-y-1 text-xs text-ink-soft">
                {run.errors.map((e) => (
                  <li key={`${e.node}-${e.message}`}>
                    <span className="font-medium text-ink">{stageLabel(e.node)}</span>: {e.message}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </Card>
        <p className="text-xs text-ink-faint">
          Your own runs are kept in this browser. Other runs still appear in{" "}
          <Link href="/activity" className="text-ink-soft underline-offset-2 hover:underline">
            activity
          </Link>
          .
        </p>
      </div>
    </div>
  );
}

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-start justify-between gap-4">
      <dt className="text-ink-soft">{label}</dt>
      <dd className="text-right font-medium text-ink">{value}</dd>
    </div>
  );
}

function capitalize(value: string): string {
  return value.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
}
