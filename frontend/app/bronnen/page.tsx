"use client";

import { useEffect, useState } from "react";
import { api, ApiStatus, BronInfo } from "@/lib/api";
import { IconExternal, IconRefresh } from "@/components/Icons";

// Hoe zet je een bron aan? (sleutel in .env)
const INSTELLEN: Record<string, { sleutel: string; waar: string; url: string }[]> = {
  linkedin: [
    { sleutel: "SERPER_API_KEY", waar: "serper.dev: Google-resultaten, beste dekking, 2500 gratis zoekvragen", url: "https://serper.dev" },
    { sleutel: "BRAVE_API_KEY", waar: "Brave Search API", url: "https://brave.com/search/api/" },
    { sleutel: "LINKUP_API_KEY", waar: "Linkup: Frans bedrijf, EU", url: "https://www.linkup.so" },
  ],
  github: [{ sleutel: "GITHUB_TOKEN", waar: "github.com > Settings > Developer settings > Fine-grained token (geen rechten nodig)", url: "https://github.com/settings/tokens" }],
  openalex: [{ sleutel: "OPENALEX_API_KEY", waar: "optioneel; gratis sleutel voorkomt afremmen", url: "https://openalex.org/rest-api" }],
  orcid: [],
};

export default function Bronnen() {
  const [s, setS] = useState<ApiStatus | null>(null);
  const [bronnen, setBronnen] = useState<BronInfo[]>([]);
  const [fout, setFout] = useState<string | null>(null);

  const laad = (ververs = false) => {
    api.status(ververs).then(setS).catch((e) => setFout(e.message));
    api.bronnen().then(setBronnen).catch(() => {});
  };
  useEffect(() => laad(), []);

  return (
    <>
      <div className="topline">
        <div className="crumbs"><span>Instellingen</span><span aria-hidden="true">/</span><span>Bronnen en instellingen</span></div>
      </div>
      <div className="pagehead">
        <div className="pagehead__text">
          <h1 className="utrecht-heading-1">Bronnen en instellingen</h1>
          <p className="lead">Waar de tool zoekt, welk AI-model er werkt en waar de gegevens naartoe gaan. Sleutels zet je in het bestand <code className="mono">.env</code>; herstart daarna de backend.</p>
        </div>
        <button type="button" className="utrecht-button utrecht-button--secondary-action" onClick={() => laad(true)}><IconRefresh />Opnieuw controleren</button>
      </div>
      {fout && <div className="error">{fout}</div>}

      <section className="card card--pad stack-sm" aria-labelledby="br-kop">
        <h2 id="br-kop">Bronnen</h2>
        <table className="utrecht-table utrecht-table--html-table compare">
          <thead><tr><th>Bron</th><th>Wat vind je er</th><th>Status</th><th>Instellen</th></tr></thead>
          <tbody>
            {bronnen.map((b) => (
              <tr key={b.id}>
                <td><strong>{b.kort}</strong><div className="small"><a href={b.website} target="_blank" rel="noreferrer">{b.website.replace("https://", "")}</a></div></td>
                <td className="small">{b.uitleg}</td>
                <td>
                  <span className={`pill ${b.beschikbaar ? "pill--ok" : "pill--warn"}`}>{b.beschikbaar ? "Actief" : "Niet ingesteld"}</span>
                  {b.melding && <div className="small muted" style={{ marginTop: 4 }}>{b.melding}</div>}
                </td>
                <td className="small">
                  {(INSTELLEN[b.id] ?? []).length === 0 ? <span className="muted">Geen sleutel nodig</span> : (INSTELLEN[b.id] ?? []).map((i) => (
                    <div key={i.sleutel} style={{ marginBottom: 6 }}>
                      <code className="mono">{i.sleutel}</code> · <a href={i.url} target="_blank" rel="noreferrer">{i.waar} <IconExternal size={12} /></a>
                    </div>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card card--pad stack-sm" aria-labelledby="ai-kop">
        <h2 id="ai-kop">AI-model</h2>
        <table className="utrecht-table utrecht-table--html-table compare">
          <tbody>
            <tr><td>Aanbieder</td><td>{s?.ai.label ?? "…"}{s?.ai.melding && <div className="small muted">{s.ai.melding}</div>}</td></tr>
            <tr><td>Zoekplan maken</td><td><code className="mono">{s?.ai.model_slim ?? "–"}</code> <span className="small muted">· één keer per vacature, zo slim mogelijk</span></td></tr>
            <tr><td>Kandidaten beoordelen</td><td><code className="mono">{s?.ai.model ?? "–"}</code> <span className="small muted">· per kandidaat, snel en goedkoop</span></td></tr>
            <tr><td>Binnen de EU</td><td><span className={`pill ${s?.ai.eu ? "pill--ok" : "pill--warn"}`}>{s ? (s.ai.eu ? "Ja" : "Nee") : "…"}</span> <span className="small muted">Alleen-EU-modus staat {s?.alleen_eu ? "aan" : "uit"}.</span></td></tr>
            <tr><td>Wat gaat naar het model</td><td className="small">De vacaturetekst en per kandidaat alleen voornaam en beroepsgegevens. Nooit achternaam of e-mailadres.</td></tr>
          </tbody>
        </table>
        <p className="small muted" style={{ margin: 0 }}>Modellen kies je in <code className="mono">.env</code> met bijvoorbeeld <code className="mono">OPENAI_MODEL_SLIM</code> en <code className="mono">OPENAI_MODEL</code> (of de MISTRAL_/OPENROUTER_-varianten).</p>
      </section>

      <section className="card card--pad stack-sm" aria-labelledby="login-kop">
        <h2 id="login-kop">Inloggen (Microsoft Entra ID)</h2>
        <table className="utrecht-table utrecht-table--html-table compare">
          <tbody>
            <tr><td>Status</td><td><span className={`pill ${s?.inloggen?.aan ? "pill--ok" : "pill--warn"}`}>{s?.inloggen ? (s.inloggen.aan ? "Aan" : "Uit") : "…"}</span> <span className="small muted">{s?.inloggen?.melding}</span></td></tr>
            <tr><td>Redirect-URI</td><td><code className="mono">{s?.inloggen?.redirect_uri ?? "–"}</code> <span className="small muted">· moet precies zo in de app-registratie staan (platform Web)</span></td></tr>
            {s?.inloggen?.aan && <tr><td>Bewijs van de app</td><td>{s.inloggen.methode === "certificaat" ? "Certificaat" : "Client secret"}</td></tr>}
            <tr><td>Wat de tool krijgt</td><td className="small">Alleen je naam, e-mailadres en vaste gebruikers-ID, om te weten wie er is ingelogd. Geen toegang tot je mail, agenda of bestanden; tokens van Microsoft worden niet bewaard.</td></tr>
          </tbody>
        </table>
        <p className="small muted" style={{ margin: 0 }}>Instellen met <code className="mono">ENTRA_TENANT_ID</code>, <code className="mono">ENTRA_CLIENT_ID</code> en <code className="mono">ENTRA_CLIENT_SECRET</code> in <code className="mono">.env</code>. Wat je van IT nodig hebt, staat in <code className="mono">ENTRA-ID.md</code>.</p>
      </section>

      <section className="card card--pad stack-sm" aria-labelledby="avg-kop">
        <h2 id="avg-kop">Privacy (AVG)</h2>
        <ul className="small" style={{ margin: 0, paddingLeft: 20, lineHeight: 1.7 }}>
          <li>Alleen openbare gegevens via officiële API&apos;s en zoekmachines. LinkedIn zelf wordt niet bezocht of gescrapet.</li>
          <li>Iedere mail noemt eerlijk waar je iemand vond (art. 14 AVG).</li>
          <li>E-mailadressen worden alleen bewaard als de persoon ze zelf openbaar zette (GitHub). Nooit van OpenAlex of ORCID.</li>
          <li>Zoekopdrachten met alle kandidaten worden na {s?.bewaartermijn_dagen ?? "…"} dagen automatisch verwijderd. Handmatig verwijderen kan altijd.</li>
          <li>Laat voor gebruik in productie een DPIA uitvoeren en de voorwaarden van elke bron en AI-aanbieder controleren.</li>
        </ul>
      </section>
    </>
  );
}
