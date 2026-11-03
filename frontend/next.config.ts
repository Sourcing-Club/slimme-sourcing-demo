import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  // Alleen pagina's met een eigen `instant`-instelling controleren. Afgeschermde pagina's (AuthGuard)
  // renderen niet vooraf en gaven anders bij elke page een melding in `next dev`. Teambesluit, zie issue #156.
  experimental: {
    instantInsights: {
      validationLevel: "manual-warning",
    },
  },
};

export default nextConfig;
