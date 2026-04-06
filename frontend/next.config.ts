import type { NextConfig } from "next";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api/v1';
const BACKEND_BASE = API_URL.replace('/api/v1', '');

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/v1/:path*',
        destination: `${BACKEND_BASE}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
