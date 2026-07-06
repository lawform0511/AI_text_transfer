const rawBackendUrl = process.env.BACKEND_URL || "http://127.0.0.1:8000";

function normalizeBackendUrl(raw: string): string {
  const trimmed = raw.trim().replace(/\/$/, "");
  if (!trimmed) {
    return "http://127.0.0.1:8000";
  }
  if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
    return trimmed;
  }
  // Render Blueprint fromService host → https://hostname
  return `https://${trimmed}`;
}

const backendUrl = normalizeBackendUrl(rawBackendUrl);

const nextConfig = {
  output: "standalone",
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${backendUrl}/api/:path*`,
      },
      {
        source: "/health",
        destination: `${backendUrl}/health`,
      },
    ];
  },
};

export default nextConfig;
