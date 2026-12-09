"use client";

import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";
import {
  api,
  ApiError,
  type ActivityEvent,
  type Doctor,
  type Outreach,
  type RegistrationStatus,
} from "@/lib/api";
import { fullTime, initals, outcomeLabel, stageLabel, stageTone } from "@/lib/format";
import { ActivityFeed } from "@/components/activity-feed";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  LoadingBlock,
  PageHeader,
  SectionTitle,
  Skeleton,
} from "@/components/ui";

export default function DoctorDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);

  const [doctor, setDoctor] = useState<Doctor | null>(null);
  const [activity, setActivity] = useState<ActivityEvent[] | null>(null);
  const [outreach, setOutreach] = useState<Outreach | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    setNotFound(false);
    Promise.all([
      api.doctor(id),
      api.activityForDoctor(id),
      api.latestOutreach(id),
    ])
      .then(([d, a, o]) => {
        setDoctor(d);
        setActivity(a);
        setOutreach(o);
      })
      .catch((e: Error) => {
        if (e instanceof ApiError && e.status === 404) setNotFound(true);
        else setError(e.message);
      });
  }, [id]);

  useEffect(load, [load]);

  async function toggleRegistration() {
    if (!doctor) return;
    const next: RegistrationStatus =
      doctor.registration_status === "registered" ? "not_registered" : "registered";
    setPending("registration");
    setNotice(null);
    try {
      setDoctor(await api.setRegistration(doctor.id, next));
      setNotice(
        next === "registered" ? "Marked as registered." : "Marked as awaiting registration.",
      );
    } catch (e) {
      setNotice((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  async function sendInvite() {
    if (!doctor) return;
    setPending("email");
    setNotice(null);
    try {
      const log = await api.sendEmail(doctor.id);
      setNotice(
        log.status === "sent"
          ? "Invitation sent."
          : `Invitation not delivered: ${log.error_message ?? "provider failed"}.`,
      );
      setActivity(await api.activityForDoctor(doctor.id));
    } catch (e) {
      setNotice((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  if (notFound) {
    return (
      <div className="rise space-y-6">
        <ErrorState message="That doctor does not exist or was removed." />
        <Link href="/doctors" className="text-sm text-ink-soft hover:text-ink">
          Back to doctors
        </Link>
      </div>
    );
  }

  if (error) return <div className="rise"><ErrorState message={error} onRetry={load} /></div>;

  if (!doctor) {
    return (
      <div className="rise space-y-6">
        <Skeleton className="h-24" />
        <LoadingBlock rows={2} />
        <LoadingBlock rows={4} />
      </div>
    );
  }

  return (
    <div className="rise space-y-8">
      <Link href="/doctors" className="text-sm text-ink-soft hover:text-ink">
        ← Doctors
      </Link>

      <PageHeader
        title={doctor.name}
        lead={`${doctor.specialization ?? "Specialization not set"} · ${
          doctor.city ?? "City not set"
        }`}
        aside={
          <div className="flex flex-wrap gap-2">
            <Button
              variant="quiet"
              onClick={toggleRegistration}
              busy={pending === "registration"}
            >
              {doctor.registration_status === "registered"
                ? "Mark awaiting"
                : "Mark registered"}
            </Button>
            <Button onClick={sendInvite} busy={pending === "email"}>
              Send invitation
            </Button>
          </div>
        }
      />

      {notice ? (
        <p role="status" className="rounded-md border border-rule bg-paper-sunk px-4 py-2.5 text-sm text-ink">
          {notice}
        </p>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <section aria-label="Contact details">
          <SectionTitle>Record</SectionTitle>
          <Card className="divide-y divide-rule text-sm">
            <Row label="Email">
              <a href={`mailto:${doctor.email}`} className="text-ink hover:underline">
                {doctor.email}
              </a>
            </Row>
            <Row label="Phone">
              {doctor.phone ? (
                <a href={`tel:${doctor.phone}`} className="text-ink hover:underline">
                  {doctor.phone}
                </a>
              ) : (
                <span className="text-ink-soft">Not set — calls will be demo mode</span>
              )}
            </Row>
            <Row label="City">{doctor.city ?? <Muted>Not set</Muted>}</Row>
            <Row label="Specialization">
              {doctor.specialization ?? <Muted>Not set</Muted>}
            </Row>
            <Row label="Registration">
              <Badge
                tone={
                  doctor.opted_out
                    ? "slate"
                    : doctor.registration_status === "registered"
                      ? "jade"
                      : "amber"
                }
              >
                {doctor.opted_out
                  ? "Opted out"
                  : doctor.registration_status === "registered"
                    ? "Registered"
                    : "Awaiting"}
              </Badge>
            </Row>
            <Row label="Added">{fullTime(doctor.created_at)}</Row>
          </Card>
        </section>

        <section aria-label="Onboarding status">
          <SectionTitle
            aside={
              <Link href="/outreach" className="text-sm text-ink-soft hover:text-ink">
                Outreach
              </Link>
            }
          >
            Onboarding status
          </SectionTitle>
          {outreach ? (
            <OutreachSummary outreach={outreach} />
          ) : (
            <Card className="px-5 py-6">
              <p className="text-sm text-ink-soft">
                No workflow run started from this browser yet.
              </p>
              <Link
                href="/outreach"
                className="mt-3 inline-flex rounded-md bg-oxblood px-3.5 py-2 text-sm font-medium text-paper hover:bg-oxblood-deep"
              >
                Start onboarding
              </Link>
            </Card>
          )}
        </section>
      </div>

      <section aria-label="Communication history">
        <SectionTitle>Communication history</SectionTitle>
        {activity === null ? (
          <LoadingBlock rows={3} />
        ) : activity.length === 0 ? (
          <EmptyState
            title="No contact yet"
            hint="Send an invitation or start the onboarding workflow to record the first event."
          />
        ) : (
          <ActivityFeed events={activity} showDoctor={false} />
        )}
      </section>
    </div>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4 px-5 py-3">
      <span className="text-ink-soft">{label}</span>
      <span className="text-right text-ink">{children}</span>
    </div>
  );
}

function Muted({ children }: { children: React.ReactNode }) {
  return <span className="text-ink-soft">{children}</span>;
}

function OutreachSummary({ outreach }: { outreach: Outreach }) {
  return (
    <Card className="divide-y divide-rule text-sm">
      <div className="flex items-center justify-between px-5 py-3">
        <span className="text-ink-soft">Stage</span>
        <Badge tone={stageTone(outreach.current_stage, outreach.status)}>
          {stageLabel(outreach.current_stage)}
        </Badge>
      </div>
      <Row label="Email">{outreach.email_status}</Row>
      <Row label="Call">
        {outreach.call_outcome
          ? outcomeLabel(outreach.call_outcome)
          : outreach.call_status.replaceAll("_", " ")}
      </Row>
      {outreach.registration_status ? (
        <Row label="Observed registration">
          {outreach.registration_status === "registered" ? "Registered" : "Awaiting"}
        </Row>
      ) : null}
      <Row label="Started">{fullTime(outreach.created_at)}</Row>
      <Row label="Finished">{outreach.completed_at ? fullTime(outreach.completed_at) : "In progress"}</Row>
      {outreach.errors.length > 0 ? (
        <div className="px-5 py-3">
          <p className="text-ink-soft">Errors</p>
          <ul className="mt-1 space-y-1">
            {outreach.errors.map((err) => (
              <li key={`${err.node}-${err.message}`} className="text-oxblood">
                {stageLabel(err.node)}: {err.message}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </Card>
  );
}
