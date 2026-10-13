"use client";

import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { api, Zoekopdracht } from "@/lib/api";
import { useGebruiker, useMagLaden } from "@/components/Inlogpoort";

// Kop in Rijkshuisstijl: logo met lint in het midden, daaronder de menubalk in lintblauw.
export default function SiteHeader() {
  const pad = usePathname();
  const params = useParams<{ id?: string }>();
  const [lijst, setLijst] = useState<Zoekopdracht[]>([]);
  const gebruiker = useGebruiker();
  const magLaden = useMagLaden();

  useEffect(() => {
    if (!magLaden) return;
    let actief = true;
    const laad = () => api.zoekopdrachten().then((l) => actief && setLijst(l)).catch(() => {});
    laad();
    const t = setInterval(laad, 5000);
    return () => {
      actief = false;
      clearInterval(t);
    };
  }, [magLaden]);

  const uitloggen = async () => {
    try {
      await api.uitloggen();
    } finally {
      window.location.assign("/inloggen?uitgelogd=1");
    }
  };

  const id = params?.id ?? (lijst[0] ? String(lijst[0].id) : undefined);
  const huidige = lijst.find((z) => String(z.id) === id);
  const open = huidige?.tellingen.open ?? 0;
  const basis = id ? `/zoekopdrachten/${id}` : null;

  const link = (href: string | null, label: string, actief: boolean, badge?: number) => (
    <Link
      href={href ?? "#"}
      className="menu__link"
      aria-current={actief ? "page" : undefined}
      aria-disabled={href ? undefined : "true"}
      tabIndex={href ? undefined : -1}
    >
      {label}
      {badge ? <span className="menu__badge" aria-label={`${badge} open`}>{badge}</span> : null}
    </Link>
  );

  return (
    <header>
      <div className="kop">
        <div className="wrap kop__logo">
          <Link href="/" className="logo" aria-label="Nederlandse Voedsel- en Warenautoriteit, naar de startpagina">
            <span className="logo__lint" aria-hidden="true" />
            <span className="logo__tekst" aria-hidden="true">
              <span className="logo__naam">Nederlandse Voedsel- en</span>
              <span className="logo__naam">Warenautoriteit</span>
              <span className="logo__sub">Ministerie van Landbouw, Visserij,<br />Voedselzekerheid en Natuur</span>
            </span>
          </Link>
        </div>
      </div>
      <nav className="menu" aria-label="Hoofdmenu">
        <div className="wrap menu__in">
          <Link href="/" className="menu__app">Slimme Sourcing</Link>
          {link("/", "Nieuwe zoekopdracht", pad === "/")}
          {link(basis, "Resultaten", !!basis && pad === basis)}
          {link(basis && `${basis}/beoordelen`, "Beoordelen", pad.endsWith("/beoordelen"), open)}
          {link(basis && `${basis}/export`, "Export naar Word", pad.endsWith("/export"))}
          <span className="menu__spacer" />
          {link("/bronnen", "Bronnen en instellingen", pad === "/bronnen")}
          {gebruiker?.ingelogd && (
            <>
              <span className="menu__gebruiker" title={gebruiker.email ?? undefined}>{gebruiker.naam || gebruiker.email}</span>
              <button type="button" className="menu__link menu__knop" onClick={uitloggen}>Uitloggen</button>
            </>
          )}
        </div>
      </nav>
    </header>
  );
}
