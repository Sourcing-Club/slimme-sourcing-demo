import type { NextConfig } from "next";

const API = process.env.SOURCING_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  devIndicators: false,
  // De vacature-analyse door een slim AI-model kan langer dan de standaard 30 s duren.
  experimental: { proxyTimeout: 300_000 },
  // Alle /api-verzoeken gaan naar de Python-backend.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API}/api/:path*` }];
  },
};

export default nextConfig;
