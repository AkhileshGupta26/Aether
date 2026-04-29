import type { NextConfig } from 'next';

const backendHttpUrl =
  process.env.BACKEND_HTTP_URL ||
  process.env.NEXT_PUBLIC_BACKEND_HTTP ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://127.0.0.1:8000';

const config: NextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${backendHttpUrl}/api/:path*`,
      },
    ];
  },
};

export default config;
