import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV === "development";

// Content-Security-Policy (issue #172, tweede verdediging tegen XSS naast React-escaping en `react/no-danger`).
// - Scripts, verzoeken, lettertypen en afbeeldingen alleen van onze eigen site: geïnjecteerde code kan geen
//   extern script laden en geen gegevens naar een ander domein sturen.
// - frame-ancestors 'none': geen clickjacking (het inlogscherm kan niet in een iframe van een andere site).
// - base-uri en form-action 'self': een geïnjecteerde <base> of <form> kan links en het inlogformulier niet omleiden.
// 'unsafe-inline' is nodig voor de inline scripts van Next. Een nonce kan niet met cacheComponents (Partial Prerendering),
// zie node_modules/next/dist/docs/01-app/02-guides/content-security-policy.md. 'unsafe-eval' alleen in `next dev`.
const contentSecurityPolicy = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' blob: data:",
  "font-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const nextConfig: NextConfig = {
  // Klein Docker-image: alleen de bestanden die de server nodig heeft (frontend/Dockerfile).
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  // Geen "X-Powered-By: Next.js": een aanvaller hoeft niet te weten welk framework (en welke kwetsbaarheden) we hebben.
  poweredByHeader: false,
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: contentSecurityPolicy },
          // De browser raadt het bestandstype niet zelf (een tekstbestand wordt nooit als script uitgevoerd).
          { key: "X-Content-Type-Options", value: "nosniff" },
          // HSTS: na één bezoek via HTTPS gebruikt de browser twee jaar lang alleen nog HTTPS voor deze site.
          // HTTPS zelf regelt het platform waar de app 24/7 draait. Via http://localhost negeert de browser deze header.
          // Niet in `next dev`, zodat een lokale HTTPS-test andere projecten op localhost niet blokkeert.
          ...(isDev ? [] : [{ key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" }]),
        ],
      },
    ];
  },
  // Alleen pagina's met een eigen `instant`-instelling controleren. Afgeschermde pagina's (AuthGuard)
  // renderen niet vooraf en gaven anders bij elke page een melding in `next dev`. Teambesluit, zie issue #156.
  experimental: {
    instantInsights: {
      validationLevel: "manual-warning",
    },
  },
};

export default nextConfig;
