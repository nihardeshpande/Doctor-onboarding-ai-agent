import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // In local development the backend runs on its own port. Proxying /api/* here
  // mirrors production (where a route handler forwards to the service binding)
  // so the browser always talks to a same-origin path. On Vercel, BACKEND_URL is
  // injected by the service binding and the route handler takes over; this
  // rewrite is not applied there.
  async rewrites() {
    const local = process.env.BACKEND_URL ?? "http://localhost:8000";
    return [
      {
        source: "/api/:path*",
        destination: `${local.replace(/\/$/, "")}/:path*`,
      },
    ];
  },
};

export default nextConfig;
