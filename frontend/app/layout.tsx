import type { Metadata } from "next";
import "@fontsource/fira-sans/400.css";
import "@fontsource/fira-sans/400-italic.css";
import "@fontsource/fira-sans/500.css";
import "@fontsource/fira-sans/600.css";
import "@fontsource/fira-sans/700.css";
import "@rijkshuisstijl-community/design-tokens/dist/lintblauw/root.css";
import "@utrecht/component-library-css/dist/index.css";
import "./globals.css";
import SiteHeader from "@/components/SiteHeader";
import SiteFooter from "@/components/SiteFooter";
import Inlogpoort, { AlleenIngelogd } from "@/components/Inlogpoort";

export const metadata: Metadata = {
  title: "Slimme Sourcing",
  description: "Kandidaten zoeken in heel Europa op basis van een vacaturetekst.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="nl">
      <body className="utrecht-document">
        <div className="site">
          <a className="skiplink" href="#inhoud">Direct naar de inhoud</a>
          <Inlogpoort>
            <SiteHeader />
            <main id="inhoud" className="main"><AlleenIngelogd>{children}</AlleenIngelogd></main>
            <SiteFooter />
          </Inlogpoort>
        </div>
      </body>
    </html>
  );
}
