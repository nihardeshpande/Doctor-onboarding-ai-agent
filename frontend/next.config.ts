import type { NextConfig } from "next";

// /api/* is served by the route handler in src/app/api/[...path]/route.ts both
// locally and on Vercel, so the API key is attached server-side in one place.
const nextConfig: NextConfig = {};

export default nextConfig;
