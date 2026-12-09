"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  api,
  SPECIALIZATIONS,
  type Doctor,
  type DoctorInput,
  type RegistrationStatus,
} from "@/lib/api";
import { initals } from "@/lib/format";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Field,
  inputClass,
  LoadingBlock,
  PageHeader,
} from "@/components/ui";

type StatusFilter = "all" | RegistrationStatus | "opted_out";

export default function DoctorsPage() {
  const [doctors, setDoctors] = useState<Doctor[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<StatusFilter>("all");
  const [specialization, setSpecialization] = useState("");
  const [adding, setAdding] = useState(false);

  const load = useCallback(() => {
    setError(null);
    api.doctors()
      .then(setDoctors)
      .catch((e: Error) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  const visible = useMemo(() => {
    if (!doctors) return [];
    const q = query.trim().toLowerCase();
    return doctors.filter((d) => {
      if (q && !`${d.name} ${d.email}`.toLowerCase().includes(q)) return false;
      if (status === "opted_out" && !d.opted_out) return false;
      if (status === "registered" && d.registration_status !== "registered") return false;
      if (status === "not_registered" && (d.registration_status === "registered" || d.opted_out))
        return false;
      if (specialization && d.specialization !== specialization) return false;
      return true;
    });
  }, [doctors, query, status, specialization]);

  return (
    <div className="rise space-y-6">
      <PageHeader
        title="Doctors"
        lead="Everyone in the outreach list, with registration state and recent contact."
        aside={
          <Button onClick={() => setAdding((v) => !v)} aria-expanded={adding}>
            {adding ? "Close form" : "Add doctor"}
          </Button>
        }
      />

      {adding ? (
        <AddDoctorForm
          existingSpecializations={[...new Set([
            ...SPECIALIZATIONS,
            ...(doctors ?? []).map((d) => d.specialization).filter(Boolean),
          ])] as string[]}
          onCreated={() => {
            setAdding(false);
            load();
          }}
        />
      ) : null}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search name or email"
          aria-label="Search doctors"
          className={`${inputClass} sm:max-w-xs`}
        />
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value as StatusFilter)}
          aria-label="Filter by registration"
          className={`${inputClass} sm:w-auto`}
        >
          <option value="all">Any registration</option>
          <option value="registered">Registered</option>
          <option value="not_registered">Awaiting</option>
          <option value="opted_out">Opted out</option>
        </select>
        <select
          value={specialization}
          onChange={(e) => setSpecialization(e.target.value)}
          aria-label="Filter by specialization"
          className={`${inputClass} sm:w-auto`}
        >
          <option value="">Any specialization</option>
          {SPECIALIZATIONS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        {doctors ? (
          <p className="sm:ml-auto text-sm text-ink-soft">
            {visible.length} of {doctors.length}
          </p>
        ) : null}
      </div>

      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : doctors === null ? (
        <LoadingBlock rows={5} />
      ) : doctors.length === 0 ? (
        <EmptyState
          title="No doctors on the ward list"
          hint="Add a doctor by hand, or seed the demo record from the backend seed script."
          action={<Button onClick={() => setAdding(true)}>Add the first doctor</Button>}
        />
      ) : visible.length === 0 ? (
        <EmptyState
          title="No doctors match those filters"
          hint="Try a different search or clear the registration and specialization filters."
          action={
            <Button
              variant="quiet"
              onClick={() => {
                setQuery("");
                setStatus("all");
                setSpecialization("");
              }}
            >
              Clear filters
            </Button>
          }
        />
      ) : (
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-sm">
            <thead>
              <tr className="border-b border-rule text-left text-xs font-medium text-ink-soft">
                <th className="px-4 py-3 font-medium">Doctor</th>
                <th className="px-4 py-3 font-medium">Contact</th>
                <th className="px-4 py-3 font-medium">City</th>
                <th className="px-4 py-3 font-medium">Specialization</th>
                <th className="px-4 py-3 font-medium">Registration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {visible.map((doctor) => (
                <tr key={doctor.id} className="group transition-colors hover:bg-paper-sunk/40">
                  <td className="px-4 py-3">
                    <Link href={`/doctors/${doctor.id}`} className="flex items-center gap-3">
                      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-paper-sunk font-serif text-sm text-ink-soft">
                        {initals(doctor.name)}
                      </span>
                      <span className="font-medium text-ink underline-offset-2 group-hover:underline">
                        {doctor.name}
                      </span>
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <div className="text-ink">{doctor.email}</div>
                    <div className="text-xs text-ink-soft">{doctor.phone ?? "No phone"}</div>
                  </td>
                  <td className="px-4 py-3 text-ink-soft">{doctor.city ?? "—"}</td>
                  <td className="px-4 py-3 text-ink-soft">{doctor.specialization ?? "—"}</td>
                  <td className="px-4 py-3">
                    <RegistrationBadge doctor={doctor} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

function RegistrationBadge({ doctor }: { doctor: Doctor }) {
  if (doctor.opted_out) return <Badge tone="slate">Opted out</Badge>;
  return doctor.registration_status === "registered" ? (
    <Badge tone="jade">Registered</Badge>
  ) : (
    <Badge tone="amber">Awaiting</Badge>
  );
}

function AddDoctorForm({
  existingSpecializations,
  onCreated,
}: {
  existingSpecializations: string[];
  onCreated: () => void;
}) {
  const [form, setForm] = useState<DoctorInput>({ name: "", email: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const field = (key: keyof DoctorInput) => ({
    value: form[key] ?? "",
    onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value })),
  });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const payload: DoctorInput = {
      name: form.name.trim(),
      email: form.email.trim(),
      ...(form.phone?.trim() ? { phone: form.phone.trim() } : {}),
      ...(form.city?.trim() ? { city: form.city.trim() } : {}),
      ...(form.specialization?.trim() ? { specialization: form.specialization.trim() } : {}),
    };
    try {
      await api.createDoctor(payload);
      onCreated();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-5 sm:p-6">
      <form onSubmit={submit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Full name">
            <input {...field("name")} required placeholder="Dr. Anjali Rao" className={inputClass} />
          </Field>
          <Field label="Email">
            <input
              {...field("email")}
              required
              type="email"
              placeholder="anjali.rao@example.in"
              className={inputClass}
            />
          </Field>
          <Field label="Phone" hint="E.164 format works best for calls, e.g. +919876543210">
            <input {...field("phone")} placeholder="+919876543210" className={inputClass} />
          </Field>
          <Field label="City">
            <input {...field("city")} placeholder="Pune" className={inputClass} />
          </Field>
          <Field label="Specialization">
            <select {...field("specialization")} className={inputClass}>
              <option value="">Choose…</option>
              {existingSpecializations.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </Field>
        </div>
        {error ? (
          <p role="alert" className="text-sm text-oxblood">
            {error}
          </p>
        ) : null}
        <div className="flex items-center gap-2">
          <Button type="submit" busy={busy}>
            Add doctor
          </Button>
          <span className="text-xs text-ink-faint">
            Synthetic records are fine — this is a demo dataset.
          </span>
        </div>
      </form>
    </Card>
  );
}
