"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useGebruiker } from "@/components/Inlogpoort";

// Bekende foutcodes van Microsoft Entra ID, met wat je eraan doet.
const HINTS: [string, string][] = [
  ["AADSTS50105", "Je account is nog niet toegevoegd aan deze applicatie. Vraag IT om je toe te voegen aan de toegestane groep."],
  ["AADSTS7000215", "Het client secret in .env klopt niet. Controleer ENTRA_CLIENT_SECRET (de waarde, niet de secret-ID)."],
  ["AADSTS7000222", "Het client secret is verlopen. Vraag IT om een nieuw secret en zet dat in .env."],
  ["AADSTS700016", "De applicatie is niet gevonden in deze tenant. Controleer ENTRA_CLIENT_ID en ENTRA_TENANT_ID."],
  ["AADSTS65001", "Er is nog geen toestemming (admin consent) gegeven voor de rechten van deze applicatie. Vraag IT dit te doen."],
];

export default function Inloggen() {
  const gebruiker = useGebruiker();
  const [melding, setMelding] = useState<{ fout: string | null; uitgelogd: boolean }>({ fout: null, uitgelogd: false });

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    setMelding({ fout: q.get("fout"), uitgelogd: q.get("uitgelogd") === "1" });
  }, []);

  const hint = melding.fout ? HINTS.find(([code]) => melding.fout!.includes(code))?.[1] : undefined;

  return (
    <>
      <div className="pagehead">
        <div className="pagehead__text">
          <h1 className="utrecht-heading-1">Inloggen</h1>
          <p className="lead">Je logt in met je werkaccount (Microsoft Entra ID). De tool krijgt alleen je naam en e-mailadres.</p>
        </div>
      </div>

      {melding.uitgelogd && !gebruiker?.ingelogd && (
        <div className="notice" role="status">
          <h2>Je bent uitgelogd</h2>
          <p>Je bent uitgelogd uit Slimme Sourcing. Je Microsoft-account op deze computer blijft gewoon ingelogd.</p>
        </div>
      )}
      {melding.fout && (
        <div className="error" role="alert">
          <strong>Inloggen is niet gelukt.</strong> {melding.fout}
          {hint && <p style={{ margin: "8px 0 0" }}>{hint}</p>}
        </div>
      )}

      <section className="card card--pad stack-sm">
        {gebruiker?.ingelogd ? (
          <>
            <p style={{ margin: 0 }}>Je bent ingelogd als <strong>{gebruiker.naam}</strong> ({gebruiker.email}).</p>
            <div className="row"><Link className="utrecht-button utrecht-button--primary-action" href="/">Naar Slimme Sourcing</Link></div>
          </>
        ) : gebruiker && !gebruiker.verplicht ? (
          <>
            <p style={{ margin: 0 }}>Inloggen staat uit: Entra ID is niet ingesteld in <code className="mono">.env</code>. Iedereen op deze computer kan de tool gebruiken.</p>
            <div className="row"><Link className="utrecht-button utrecht-button--primary-action" href="/">Naar Slimme Sourcing</Link></div>
          </>
        ) : (
          <div className="row">
            <a className="utrecht-button utrecht-button--primary-action" href="/api/auth/inloggen">Inloggen met je werkaccount</a>
          </div>
        )}
      </section>
    </>
  );
}
