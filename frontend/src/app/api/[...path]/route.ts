import { NextResponse } from "next/server";

// Server-side proxy to the internal backend service. The browser calls the
// same-origin path /api/*; this handler forwards it over the Vercel service
// binding (BACKEND_URL), which only resolves inside server functions.
export const dynamic = "force-dynamic";

async function forward(request: Request, ctx: { params: Promise<{ path: string[] }> }) {
  const base = process.env.BACKEND_URL;
  if (!base) {
    return NextResponse.json(
      { detail: "BACKEND_URL is not configured" },
      { status: 500 },
    );
  }

  const { path } = await ctx.params;
  const incoming = new URL(request.url);
  const target = new URL(`${base.replace(/\/$/, "")}/${path.join("/")}${incoming.search}`);

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);

  const res = await fetch(target, {
    method: request.method,
    headers,
    body: ["GET", "HEAD"].includes(request.method) ? undefined : await request.text(),
    cache: "no-store",
  });

  return new NextResponse(res.body, {
    status: res.status,
    headers: { "content-type": res.headers.get("content-type") ?? "application/json" },
  });
}

export const GET = forward;
export const POST = forward;
export const PATCH = forward;
export const DELETE = forward;
