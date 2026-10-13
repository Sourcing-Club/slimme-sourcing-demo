"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { api, initialen, Kandidaat, KandidaatKort, Zoekopdracht } from "@/lib/api";
import { IconDownload } from "@/components/Icons";

const SECTIES = [
  { id: "samenvatting", label: "Samenvatting van het profiel", aan: true },
  { id: "match", label: "Matchuitleg per eis", aan: true },
  { id: "mail", label: "Concept-benaderingsmail", aan: true },
  { id: "bronnen", label: "Bronvermelding", aan: true },
  { id: "notities", label: "Notities van de recruiter", aan: false },
];

export default function Export() {
  const { id } = useParams<{ id: string }>();
  const [z, setZ] = useState<Zoekopdracht | null>(null);
  const [kand, setKand] = useState<KandidaatKort[]>([]);
  const [gekozen, setGekozen] = useState<number[]>([]);
  const [secties, setSecties] = useState<string[]>(SECTIES.filter((s) => s.aan).map((s) => s.id));
  const [privacy, setPrivacy] = useState<"anoniem" | "volledig">("anoniem");
  const [eerste, setEerste] = useState<Kandidaat | null>(null);
  const [fout, setFout] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.zoekopdracht(id), api.kandidaten(id)])
      .then(([zz, kk]) => {
        setZ(zz);
        const goed = kk.filter((k) => k.status === "Goedgekeurd");
        setKand(goed);
        setGekozen(goed.map((k) => k.id));
      })
      .catch((e) => setFout(e.message));
  }, [id]);

  const geselecteerd = useMemo(() => kand.filter((k) => gekozen.includes(k.id)).sort((a, b) => (b.score ?? 0) - (a.score ?? 0)), [kand, gekozen]);

  useEffect(() => {
    if (geselecteerd[0]) api.kandidaat(geselecteerd[0].id).then(setEerste).catch(() => {});
    else setEerste(null);
  }, [geselecteerd]);

  const toggle = <T,>(lijst: T[], zet: (l: T[]) => void, w: T) => zet(lijst.includes(w) ? lijst.filter((x) => x !== w) : [...lijst, w]);
  const naam = (k: { naam: string }, i: number) => (privacy === "anoniem" ? `Kandidaat ${String.fromCharCode(65 + i)}` : k.naam);
  const vandaag = new Date().toISOString().slice(0, 10);
  const slug = (z?.titel ?? "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
  const href = `/api/zoekopdrachten/${id}/export?ids=${gekozen.join(",")}&secties=${secties.join(",")}&privacy=${privacy}`;

  const anon = (t: string | null | undefined) => {
    if (!t || privacy !== "anoniem" || !eerste) return t ?? "";
    let r = t;
    for (const d of eerste.naam.split(" ")) if (d.length > 2) r = r.replaceAll(d, "[naam]");
    return r;
  };

  if (!z) return fout ? <div className="error">{fout}</div> : <p className="muted">Laden…</p>;

  return (
    <>
      <div className="topline">
        <div className="crumbs"><Link href={`/zoekopdrachten/${id}`}>{z.titel}</Link><span aria-hidden="true">/</span><span>Export</span></div>
      </div>
      <div className="pagehead__text">
        <h1 className="utrecht-heading-1">Exporteren naar Word</h1>
        <p className="utrecht-paragraph utrecht-paragraph--lead lead">Kies welke kandidaten en onderdelen in het document komen. Het bestand is bedoeld voor overleg met de hiring manager.</p>
      </div>

      <div className="grid-2" style={{ gap: 24, alignItems: "start" }}>
        <div className="stack" style={{ gap: 20 }}>
          <section aria-labelledby="k-kop" className="card card--pad-sm">
            <div className="row" style={{ justifyContent: "space-between", marginBottom: 6 }}>
              <h2 id="k-kop" style={{ fontSize: 16 }}>Kandidaten</h2>
              <span className="small muted">{kand.length} goedgekeurd</span>
            </div>
            {kand.length === 0 && (
              <p className="small muted">Nog geen goedgekeurde kandidaten. <Link href={`/zoekopdrachten/${id}/beoordelen`}>Ga naar beoordelen</Link>.</p>
            )}
            {kand.map((k, i) => (
              <label key={k.id} className="row" style={{ minHeight: 56, borderTop: "1px solid var(--row)", cursor: "pointer", flexWrap: "nowrap", gap: 14 }}>
                <input type="checkbox" checked={gekozen.includes(k.id)} onChange={() => toggle(gekozen, setGekozen, k.id)} style={{ width: 20, height: 20, accentColor: "var(--accent)" }} />
                <div className="avatar" style={{ width: 32, height: 32, fontSize: 12 }}>{privacy === "anoniem" ? String.fromCharCode(65 + i) : initialen(k.naam)}</div>
                <span style={{ display: "flex", flexDirection: "column", flex: 1 }}>
                  <span style={{ fontWeight: 600 }}>{naam(k, i)}</span>
                  <span className="small muted">{k.land}</span>
                </span>
                <strong className="small">{k.score}%</strong>
              </label>
            ))}
          </section>

          <fieldset className="card card--pad-sm">
            <legend className="sr-only">Onderdelen</legend>
            <div aria-hidden="true" style={{ fontSize: 16, fontWeight: 600, marginBottom: 6 }}>Onderdelen</div>
            {SECTIES.map((s) => (
              <label key={s.id} className="check" style={{ fontSize: 15 }}>
                <input type="checkbox" checked={secties.includes(s.id)} onChange={() => toggle(secties, setSecties, s.id)} />
                {s.label}
              </label>
            ))}
          </fieldset>

          <fieldset className="stack-sm">
            <legend style={{ fontSize: 16 }}>Privacy</legend>
            <label className={`option ${privacy === "volledig" ? "option--on" : ""}`}>
              <input type="radio" name="privacy" checked={privacy === "volledig"} onChange={() => setPrivacy("volledig")} />
              <span style={{ display: "flex", flexDirection: "column", gap: 2 }}><strong>Volledige gegevens</strong><span className="small muted">Voor intern gebruik door HR</span></span>
            </label>
            <label className={`option ${privacy === "anoniem" ? "option--on" : ""}`}>
              <input type="radio" name="privacy" checked={privacy === "anoniem"} onChange={() => setPrivacy("anoniem")} />
              <span style={{ display: "flex", flexDirection: "column", gap: 2 }}><strong>Geanonimiseerd</strong><span className="small muted">Namen, e-mail en links weggelaten. Geschikt om te delen.</span></span>
            </label>
          </fieldset>

          <div className="row" style={{ gap: 16 }}>
            <a className="utrecht-button utrecht-button--primary-action" href={geselecteerd.length ? href : undefined} aria-disabled={!geselecteerd.length} style={{ minHeight: 48, opacity: geselecteerd.length ? 1 : 0.5, pointerEvents: geselecteerd.length ? "auto" : "none" }}>
              <IconDownload />Download Word (.docx)
            </a>
            <span className="small muted">sourcing_{slug}_{vandaag}.docx</span>
          </div>
        </div>

        <section aria-labelledby="pv-kop" className="paper-wrap">
          <div className="row" style={{ alignSelf: "stretch", justifyContent: "space-between", fontSize: 13, color: "#3E4750" }}>
            <h2 id="pv-kop" style={{ fontSize: 13 }}>Voorbeeld</h2>
            <span>Pagina 1</span>
          </div>
          <div className="paper">
            <div style={{ fontSize: 10, letterSpacing: ".08em", color: "var(--muted)", fontWeight: 600 }}>NVWA · INTERN{privacy === "anoniem" ? " · GEANONIMISEERD" : ""}</div>
            <div style={{ fontFamily: "var(--serif)", fontSize: 20, fontWeight: 600, lineHeight: 1.2 }}>Kandidatenoverzicht {z.titel}</div>
            <p style={{ margin: 0, color: "var(--muted)" }}>{new Date().toLocaleDateString("nl-NL")} · {geselecteerd.length} kandidaten</p>
            <div style={{ height: 1, background: "var(--line)" }} />
            <div style={{ fontSize: 12, fontWeight: 600 }}>Overzicht</div>
            <table>
              <thead><tr><th>Kandidaat</th><th>Land</th><th>Match</th></tr></thead>
              <tbody>{geselecteerd.slice(0, 6).map((k, i) => <tr key={k.id}><td>{naam(k, i)}</td><td>{k.land}</td><td>{k.score}%</td></tr>)}</tbody>
            </table>
            {eerste && (
              <>
                <div style={{ fontSize: 12, fontWeight: 600, marginTop: 6 }}>1. {naam(eerste, 0)}</div>
                {secties.includes("samenvatting") && <p style={{ margin: 0 }}>{anon(eerste.samenvatting)}</p>}
                {secties.includes("match") && (
                  <>
                    <div style={{ fontWeight: 600 }}>Matchuitleg</div>
                    {(eerste.eis_resultaten ?? []).map((r, i) => <p key={i} style={{ margin: 0, paddingLeft: 12 }}>• {r.eis}: {r.status.toLowerCase()}</p>)}
                  </>
                )}
                {secties.includes("mail") && (
                  <>
                    <div style={{ fontWeight: 600 }}>Concept-benaderingsmail</div>
                    <div style={{ background: "var(--bg)", borderRadius: 6, padding: "10px 12px" }}>{anon(eerste.mail_tekst).slice(0, 220)}…</div>
                  </>
                )}
                {secties.includes("notities") && eerste.notitie && <p style={{ margin: 0 }}><strong>Notitie:</strong> {eerste.notitie}</p>}
                {secties.includes("bronnen") && (
                  <p style={{ margin: 0, color: "var(--muted)", fontSize: 10, marginTop: "auto" }}>
                    Bron: {eerste.bron_type}{privacy === "volledig" ? ` (${eerste.bron_url.split(" ")[0]})` : ""}. Opgesteld met hulp van {eerste.beoordeeld_door === "ai" ? "AI" : "automatische regels"} en gecontroleerd door [naam recruiter].
                  </p>
                )}
              </>
            )}
            {!eerste && <p className="muted">Selecteer kandidaten om een voorbeeld te zien.</p>}
          </div>
        </section>
      </div>
    </>
  );
}
