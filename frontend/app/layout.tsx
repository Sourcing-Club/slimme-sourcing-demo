import type { Metadata } from "next";
import { SkipLink } from "@rijkshuisstijl-community/components-react";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { Providers } from "./providers";

// NL Design System: lettertype (lokaal, geen externe fontdienst), tokens en componentstijlen.
import "@rijkshuisstijl-community/font/dist/index.css";
import "@rijkshuisstijl-community/design-tokens/dist/index.css";
import "@rijkshuisstijl-community/components-css/dist/index.css";
import "./globals.css";

// Een eigen paginatitel per scherm (WCAG 2.4.2, issue #172): "Kandidaten beoordelen · Slimme Sourcing".
// Een scherm zonder eigen titel houdt "Slimme Sourcing".
export const metadata: Metadata = {
  title: { default: "Slimme Sourcing", template: "%s · Slimme Sourcing" },
  description: "Kandidaten vinden voor moeilijk te vullen vacatures bij de NVWA",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="nl">
      {/* rhc-theme geeft alle NL Design System-tokens door aan de componenten.
          rhc-theme--fluid-text: tekst en koppen schalen mee met de schermbreedte (kleiner op een telefoon),
          zodat een paginatitel als "Mijn zoekopdrachten" daar op één regel past. */}
      <body className="rhc-theme rhc-theme--fluid-text utrecht-body">
        <SkipLink href="#main">Naar de inhoud</SkipLink>
        {/* Ook de kop binnen Providers: daar staat de uitlogknop, die TanStack Query gebruikt. */}
        <Providers>
          <SiteHeader />
          <main id="main" className="page-content">
            {children}
          </main>
          <SiteFooter />
        </Providers>
      </body>
    </html>
  );
}
