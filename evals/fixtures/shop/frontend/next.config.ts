import type { NextConfig } from "next";

const backend = process.env.BACKEND_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  rewrites: async () => [{ source: "/api/:path*", destination: `${backend}/:path*` }],
};

export default nextConfig;
