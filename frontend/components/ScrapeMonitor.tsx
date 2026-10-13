"use client";

import { useEffect, useRef, useState } from "react";
import { api, BronInfo, BronStatus, LogRegel, Zoekopdracht } from "@/lib/api";

function klok(ts: number) {
  return new Date(ts * 1000).toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function duur(s: number) {
  if (s < 60) return `${Math.round(s)} s`;
  const m = Math.floor(s / 60);
  return m < 60 ? `${m} min ${Math.round(s % 60)} s` : `${Math.floor(m / 60)} u ${m % 60} min`;
}

const BRON_STATUS: Record<BronStatus, { tekst: string; klasse: string }> = {
  wachtrij: { tekst: "wacht", klasse: "pill" },
  bezig: { tekst: "zoekt…", klasse: "pill pill--accent" },
  klaar: { tekst: "klaar", klasse: "pill pill--ok" },
  fout: { tekst: "fout", klasse: "pill pill--bad" },
  overgeslagen: { tekst: "overgeslagen", klasse: "pill" },
  gestopt: { tekst: "gestopt", klasse: "pill pill--warn" },
};

// Voortgang van een zoekopdracht: per bron de status, plus het logboek (ingeklapt).
export default function ScrapeMonitor({ z, bronLijst }: { z: Zoekopdracht; bronLijst: BronInfo[] }) {
  const [log, setLog] = useState<LogRegel[]>([]);
  const [open, setOpen] = useState(false);
  const [nu, setNu] = useState(Date.now() / 1000);
  const laatste = useRef(0);
  const doos = useRef<HTMLDivElement>(null);
  const bezig = z.status === "bezig" || z.status === "wachtrij";

  useEffect(() => {
    laatste.current = 0;
    setLog([]);
  }, [z.id, z.gestart]);

  useEffect(() => {
    if (!bezig) return;
    const t = setInterval(() => setNu(Date.now() / 1000), 1000);
    return () => clearInterval(t);
  }, [bezig]);

  useEffect(() => {
    if (!open) return;
    let actief = true;
    const laad = async () => {
      try {
        const nieuw = await api.log(z.id, laatste.current);
        if (!actief || !nieuw.length) return;
        laatste.current = nieuw[nieuw.length - 1].id;
        setLog((oud) => [...oud, ...nieuw].slice(-1500));
      } catch {}
    };
    laad();
    if (!bezig) return () => { actief = false; };
    const t = setInterval(laad, 1500);
    return () => {
      actief = false;
      clearInterval(t);
    };
  }, [z.id, z.gestart, bezig, open]);

  useEffect(() => {
    const el = doos.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [log, open]);

  const v = z.voortgang ?? {};
  const perBron = v.bronnen ?? {};
  const gestart = z.gestart ?? z.aangemaakt;
  const verstreken = (z.afgerond ?? nu) - gestart;
  const gevonden = v.gevonden ?? 0;
  const beoordeeld = v.geanalyseerd ?? 0;

  return (
    <section className="card card--pad-sm stack-sm" aria-labelledby="scr-kop">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div className="row" style={{ gap: 10 }}>
          <h2 id="scr-kop" style={{ fontSize: 16 }}>{bezig ? "Bezig met zoeken" : "Zoektocht"}</h2>
          <span className={`pill ${z.status === "klaar" ? "pill--ok" : z.status === "fout" ? "pill--bad" : z.status === "gestopt" ? "pill--warn" : "pill--accent"}`}>
            {bezig ? z.fase || "bezig" : z.status === "klaar" ? `klaar in ${duur(verstreken)}` : z.status === "fout" ? "fout" : "gestopt"}
          </span>
          {bezig && <span className="small muted">{duur(verstreken)} bezig</span>}
        </div>
        <button type="button" className="utrecht-button utrecht-button--secondary-action btn--sm" onClick={() => setOpen(!open)} aria-expanded={open}>
          {open ? "Logboek verbergen" : "Logboek tonen"}
        </button>
      </div>
      {bezig && (
        <div className="progress progress--busy" aria-label="Voortgang">
          <div style={{ width: `${gevonden ? Math.max(8, Math.min(98, (beoordeeld / Math.max(1, gevonden)) * 100)) : 8}%` }} />
        </div>
      )}
      {z.fout && <div className="error">{z.fout}</div>}

      <div className="bronstatus">
        {Object.entries(perBron).map(([id, b]) => {
          const info = bronLijst.find((x) => x.id === id);
          const s = BRON_STATUS[b.status] ?? BRON_STATUS.wachtrij;
          return (
            <div key={id} className="bronstatus__item" title={b.melding ?? undefined}>
              <div className="row" style={{ justifyContent: "space-between", gap: 8 }}>
                <strong>{info?.kort ?? id}</strong>
                <span className={s.klasse}>{s.tekst}</span>
              </div>
              <span className="bronstatus__num">{b.kandidaten}</span>
              <span className="small muted">{b.melding ?? "kandidaten"}</span>
            </div>
          );
        })}
      </div>
      <div className="small muted">
        {gevonden} gevonden · {beoordeeld} beoordeeld · {v.samengevoegd ?? 0} samengevoegd (zelfde persoon in meerdere bronnen) · {v.verzoeken ?? 0} API-verzoeken
        {v.rate_limits ? ` · ${v.rate_limits}× even gewacht op een limiet` : ""}
      </div>
      {bezig && <p className="small muted" style={{ margin: 0 }}>Je kunt deze pagina gerust sluiten: het zoeken gaat op de achtergrond door. Kandidaten verschijnen hieronder zodra ze binnenkomen.</p>}
      {open && (
        <div className="log" ref={doos} role="log" aria-live="polite">
          {log.length === 0 && <div className="log__line"><span className="log__ts">…</span><span>Laden</span></div>}
          {log.map((l) => (
            <div key={l.id} className="log__line">
              <span className="log__ts">{klok(l.ts)}</span>
              <span className={`log__${l.niveau}`}>{l.status ? String(l.status).padEnd(3) : l.niveau === "ok" ? "✓  " : l.niveau === "fout" ? "!  " : "·  "}</span>
              <span className="log__msg">{l.bericht}{l.ms ? ` (${Math.round(l.ms)} ms)` : ""}</span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
