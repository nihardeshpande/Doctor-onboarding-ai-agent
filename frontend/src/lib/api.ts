// The browser always calls the same-origin /api prefix. In local development a
// Next rewrite forwards it to the backend port; on Vercel a route handler
// forwards it over the internal service binding.
export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "/api").replace(/\/$/, "");

export type Doctor = {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  city: string | null;
  specialization: string | null;
  registration_status: RegistrationStatus;
  opted_out: boolean;
  created_at: string;
  updated_at: string;
};

export type RegistrationStatus = "registered" | "not_registered";

export type CommunicationLog = {
  id: string;
  doctor_id: string;
  status: "sent" | "failed" | "completed" | string;
  provider_reference: string | null;
  error_message: string | null;
  sent_at: string | null;
  current_stage: string;
  channel: "email" | "voice" | string;
  outcome: string | null;
  content_or_summary: string | null;
  created_at: string;
  updated_at: string;
};

export type Outreach = {
  id: string;
  doctor_id: string;
  current_stage: string;
  status: "pending" | "completed" | "failed" | "stopped" | string;
  email_status: string;
  call_status: string;
  call_outcome: string | null;
  registration_status: RegistrationStatus | null;
  errors: { node: string; message: string }[];
  completed_at: string | null;
  created_at: string;
  updated_at: string;
};

export type Stats = {
  total_doctors: number;
  registered_doctors: number;
  awaiting_registration: number;
  emails_sent: number;
  calls_completed: number;
  active_outreach: number;
};

export type ActivityEvent = {
  id: string;
  doctor_id: string;
  doctor_name: string;
  channel: "email" | "voice" | string;
  status: string;
  current_stage: string;
  outcome: string | null;
  provider_reference: string | null;
  error_message: string | null;
  created_at: string;
};

export type DoctorInput = {
  name: string;
  email: string;
  phone?: string;
  city?: string;
  specialization?: string;
};

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, "Could not reach the API. Is the backend running?");
  }

  // A gateway-style error or HTML body means the API is down or unreachable.
  const contentType = res.headers.get("content-type") ?? "";
  if (!contentType.includes("application/json") && res.status >= 500) {
    throw new ApiError(res.status, "The API is unavailable. Check that the backend is running.");
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail) detail = JSON.stringify(body.detail);
    } catch {
      // non-JSON error body — keep the status message
    }
    throw new ApiError(res.status, detail);
  }

  return res.json() as Promise<T>;
}

export const api = {
  stats: () => request<Stats>("/stats"),
  activity: () => request<ActivityEvent[]>("/activity"),
  activityForDoctor: (id: string) =>
    request<ActivityEvent[]>(`/activity?doctor_id=${id}`),
  doctors: (params?: { registration_status?: string; specialization?: string }) => {
    const qs = new URLSearchParams(
      Object.entries(params ?? {}).filter(([, v]) => v) as [string, string][],
    ).toString();
    return request<Doctor[]>(`/doctors${qs ? `?${qs}` : ""}`);
  },
  doctor: (id: string) => request<Doctor>(`/doctors/${id}`),
  createDoctor: (input: DoctorInput) =>
    request<Doctor>("/doctors", { method: "POST", body: JSON.stringify(input) }),
  setRegistration: (id: string, registration_status: RegistrationStatus) =>
    request<Doctor>(`/doctors/${id}/registration`, {
      method: "PATCH",
      body: JSON.stringify({ registration_status }),
    }),
  sendEmail: (id: string) =>
    request<CommunicationLog>(`/doctors/${id}/send-email`, { method: "POST" }),
  // Runs have no list endpoint, so resolve the last run started in this browser.
  latestOutreach: async (doctorId: string): Promise<Outreach | null> => {
    const stored = readStoredOutreach(doctorId);
    if (!stored) return null;
    try {
      return await request<Outreach>(`/outreach/${stored}`);
    } catch {
      forgetStoredOutreach(doctorId);
      return null;
    }
  },
  outreach: (id: string) => request<Outreach>(`/outreach/${id}`),
  startOutreach: async (doctorId: string): Promise<Outreach> => {
    const outreach = await request<Outreach>(`/outreach/${doctorId}/start`, {
      method: "POST",
    });
    rememberStoredOutreach(doctorId, outreach.id);
    return outreach;
  },
};

// Outreach runs have no list endpoint yet; remember the run an operator started
// so the doctor page and the outreach page can show it. Per-browser only.
const OUTREACH_KEY = "doctor-outreach:outreach-ids";

function outreachMap(): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(localStorage.getItem(OUTREACH_KEY) ?? "{}");
  } catch {
    return {};
  }
}

export function readStoredOutreach(doctorId: string): string | null {
  return outreachMap()[doctorId] ?? null;
}

export function rememberStoredOutreach(doctorId: string, outreachId: string) {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(
      OUTREACH_KEY,
      JSON.stringify({ ...outreachMap(), [doctorId]: outreachId }),
    );
  } catch {
    // storage blocked — the outreach page still works from a fresh start
  }
}

function forgetStoredOutreach(doctorId: string) {
  if (typeof window === "undefined") return;
  const map = outreachMap();
  delete map[doctorId];
  try {
    localStorage.setItem(OUTREACH_KEY, JSON.stringify(map));
  } catch {
    // best effort
  }
}

export const SPECIALIZATIONS = [
  "Cardiology",
  "Dermatology",
  "General Medicine",
  "Gynecology",
  "Neurology",
  "Orthopedics",
  "Pediatrics",
  "Psychiatry",
  "Radiology",
  "Surgery",
];
