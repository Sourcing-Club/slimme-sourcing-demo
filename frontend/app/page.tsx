"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { DragEvent, useEffect, useRef, useState } from "react";
import { Analyse, api, BronInfo, Land, tijd, Zoekopdracht, Zoekplan } from "@/lib/api";
import TagEditor from "@/components/TagEditor";
import LandenKiezer from "@/components/LandenKiezer";
import { IconFile, IconLeft, IconSearch, IconX } from "@/components/Icons";

const STATUS_TEKST: Record<Zoekopdracht["status"], string> = {
  wachtrij: "In de wachtrij", bezig: "Bezig", klaar: "Klaar", fout: "Fout", gestopt: "Gestopt",
};
const STATUS_KLASSE: Record<Zoekopdracht["status"], string> = {
  wachtrij: "pill pill--accent", bezig: "pill pill--accent", klaar: "pill pill--ok", fout: "pill pill--bad", gestopt: "pill pill--warn",
};
const ERVARING = [
  { id: "start", label: "Starter" },
  { id: "ervaren", label: "Ervaren" },
  { id: "senior", label: "Senior" },
] as const;
const DIEPTE = [
  { id: 30, titel: "Snel", uitleg: "± 30 per bron · paar minuten · minste AI-kosten" },
  { id: 150, titel: "Grondig", uitleg: "± 150 per bron · 10-20 min · ± 5× zoveel AI-kosten" },
  { id: 500, titel: "Maximaal", uitleg: "± 500 per bron · tot een uur · ± 15× zoveel AI-kosten" },
];
const TABS = [
  { id: "bestand", label: "Bestand uploaden" },
  { id: "tekst", label: "Tekst plakken" },
  { id: "url", label: "Link naar vacature" },
] as const;

export default function NieuweZoekopdracht() {
  const router = useRouter();
  const [eerder, setEerder] = useState<Zoekopdracht[]>([]);
  const [bronLijst, setBronLijst] = useState<BronInfo[]>([]);
  const [landLijst, setLandLijst] = useState<Land[]>([]);
  const [fout, setFout] = useState<string | null>(null);

  // Stap 1: invoer
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("bestand");
  const [bestand, setBestand] = useState<File | null>(null);
  const [tekst, setTekst] = useState("");
  const [url, setUrl] = useState("");
  const [sleep, setSleep] = useState(false);
  const [analyseBezig, setAnalyseBezig] = useState(false);
  const [seconden, setSeconden] = useState(0);
  const invoer = useRef<HTMLInputElement>(null);

  // Stap 2: zoekprofiel
  const [analyse, setAnalyse] = useState<Analyse | null>(null);
  const [plan, setPlan] = useState<Zoekplan | null>(null);
  const [landen, setLanden] = useState<string[]>([]);
  const [bronnen, setBronnen] = useState<string[]>([]);
  const [diepte, setDiepte] = useState(150);
  const [gebruikAi, setGebruikAi] = useState(true);
  const [startBezig, setStartBezig] = useState(false);

  useEffect(() => {
    api.zoekopdrachten().then(setEerder).catch(() => {});
    api.landen().then(setLandLijst).catch(() => {});
    api.bronnen().then((l) => {
      setBronLijst(l);
      setBronnen(l.filter((b) => b.standaard_aan).map((b) => b.id));
    }).catch((e) => setFout(e.message));
  }, []);

  useEffect(() => {
    if (!analyseBezig) return;
    setSeconden(0);
    const t = setInterval(() => setSeconden((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [analyseBezig]);

  const klaarVoorAnalyse = (tab === "bestand" && !!bestand) || (tab === "tekst" && tekst.trim().length > 30) || (tab === "url" && /^https?:\/\/\S+/.test(url.trim()));

  const analyseer = async () => {
    setAnalyseBezig(true);
    setFout(null);
    try {
      const r = await api.analyse(tab === "bestand" && bestand ? { bestand } : tab === "url" ? { url: url.trim() } : { tekst });
      setAnalyse(r);
      setPlan(r.plan);
      setLanden(r.plan.landen ?? []);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setFout((e as Error).message);
    } finally {
      setAnalyseBezig(false);
    }
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setSleep(false);
    const f = e.dataTransfer.files?.[0];
    if (f) setBestand(f);
  };

  const zet = <K extends keyof Zoekplan>(k: K, v: Zoekplan[K]) => setPlan((p) => (p ? { ...p, [k]: v } : p));

  const start = async () => {
    if (!plan || !analyse) return;
    if (!plan.titel.trim()) return setFout("Vul een functietitel in.");
    if (!bronnen.length) return setFout("Kies minimaal één bron.");
    setStartBezig(true);
    setFout(null);
    try {
      const z = await api.nieuw({
        titel: plan.titel, ervaring: plan.ervaring, landen, talen: plan.talen, tekst: analyse.tekst,
        eisen: plan.eisen, wensen: plan.wensen, zoekplan: { ...plan, landen },
        instellingen: { max_per_bron: diepte, gebruik_ai: gebruikAi, bronnen },
      });
      router.push(`/zoekopdrachten/${z.id}`);
    } catch (err) {
      setFout((err as Error).message);
      setStartBezig(false);
    }
  };

  const regioTekst = landen.length === 0 ? "heel Europa" : landen.length === 1 ? (landLijst.find((l) => l.code === landen[0])?.naam ?? landen[0]) : `${landen.length} landen`;

  return (
    <>
      <div className="topline">
        <div className="crumbs"><span>Zoekopdrachten</span><span aria-hidden="true">/</span><span>Nieuwe zoekopdracht</span></div>
      </div>

      <div className="stappen" aria-label="Stappen">
        <span className="stappen__stap" aria-current={!plan ? "step" : undefined}><span className="stappen__num">1</span>Vacature</span>
        <span className="stappen__lijn" aria-hidden="true" />
        <span className="stappen__stap" aria-current={plan ? "step" : undefined}><span className="stappen__num">2</span>Zoekprofiel controleren</span>
        <span className="stappen__lijn" aria-hidden="true" />
        <span className="stappen__stap"><span className="stappen__num">3</span>Kandidaten beoordelen</span>
      </div>

      {fout && <div className="error" role="alert">{fout}</div>}

      {!plan || !analyse ? (
        <div className="grid-main">
          <section className="card card--pad stack" aria-labelledby="vac-kop">
            <div className="stack-sm" style={{ gap: 6 }}>
              <h1 id="vac-kop" className="utrecht-heading-1">Welke vacature wil je invullen?</h1>
              <p className="lead">Upload of plak de volledige vacaturetekst. De AI maakt er een zoekplan van, met functietitels in alle Europese talen, en zoekt daarna in heel Europa.</p>
            </div>

            <div className="tabs" role="tablist" aria-label="Manier van invoeren">
              {TABS.map((t) => (
                <button key={t.id} type="button" role="tab" aria-selected={tab === t.id} className="tabs__tab" onClick={() => setTab(t.id)}>{t.label}</button>
              ))}
            </div>

            {tab === "bestand" && (
              <div
                className={`drop${sleep ? " drop--over" : ""}${bestand ? " drop--gevuld" : ""}`}
                onDragOver={(e) => { e.preventDefault(); setSleep(true); }}
                onDragLeave={() => setSleep(false)}
                onDrop={onDrop}
                onClick={() => invoer.current?.click()}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); invoer.current?.click(); } }}
                aria-label="Vacaturebestand kiezen"
              >
                <input ref={invoer} type="file" hidden accept=".pdf,.docx,.txt,.md,.html,.htm" onChange={(e) => setBestand(e.target.files?.[0] ?? null)} />
                {bestand ? (
                  <div className="row" style={{ gap: 12 }}>
                    <span className="drop__icoon"><IconFile size={24} /></span>
                    <span style={{ display: "flex", flexDirection: "column", textAlign: "left" }}>
                      <strong>{bestand.name}</strong>
                      <span className="small muted">{Math.max(1, Math.round(bestand.size / 1024))} KB · klik om een ander bestand te kiezen</span>
                    </span>
                    <button type="button" className="utrecht-button utrecht-button--secondary-action iconbtn" aria-label="Bestand weghalen"
                      onClick={(e) => { e.stopPropagation(); setBestand(null); if (invoer.current) invoer.current.value = ""; }}><IconX /></button>
                  </div>
                ) : (
                  <>
                    <span className="drop__icoon"><IconFile size={28} /></span>
                    <strong>Sleep de vacature hierheen of klik om te kiezen</strong>
                    <span className="small muted">PDF, Word (.docx), tekst of HTML</span>
                  </>
                )}
              </div>
            )}
            {tab === "tekst" && (
              <div className="field">
                <label htmlFor="tekst" className="sr-only">Vacaturetekst</label>
                <textarea id="tekst" className="utrecht-textarea utrecht-textarea--html-textarea" style={{ minHeight: 320 }}
                  placeholder="Plak hier de volledige vacaturetekst: functie, taken, eisen, aanbod…" value={tekst} onChange={(e) => setTekst(e.target.value)} />
                <span className="help">{tekst.trim().split(/\s+/).filter(Boolean).length} woorden</span>
              </div>
            )}
            {tab === "url" && (
              <div className="field">
                <label htmlFor="url" className="utrecht-form-label label">Link naar de vacaturepagina</label>
                <input id="url" type="url" className="utrecht-textbox utrecht-textbox--html-input" placeholder="https://www.werkenvoornederland.nl/vacatures/…"
                  value={url} onChange={(e) => setUrl(e.target.value)} />
                <span className="help">De tool leest de tekst van de pagina. Lukt dat niet, plak de tekst dan zelf.</span>
              </div>
            )}

            <div className="row">
              <button type="button" className="utrecht-button utrecht-button--primary-action" onClick={analyseer} disabled={!klaarVoorAnalyse || analyseBezig}>
                <IconSearch />{analyseBezig ? "Bezig met analyseren…" : "Vacature analyseren"}
              </button>
              {analyseBezig && (
                <span className="small muted" role="status">
                  {seconden < 3 ? "Vacature lezen…" : `AI maakt een zoekplan voor heel Europa… ${seconden} s (meestal 20-60 s)`}
                </span>
              )}
            </div>
            {analyseBezig && <div className="progress progress--busy"><div style={{ width: `${Math.min(95, 5 + seconden * 2)}%` }} /></div>}
          </section>

          <aside className="stack">
            <section className="card card--pad-sm stack-sm" aria-labelledby="hoe-kop">
              <h2 id="hoe-kop">Zo werkt het</h2>
              <ol className="steps">
                {[
                  ["Vacature erin", "Upload, plak of link de volledige tekst."],
                  ["Zoekplan", "De AI bepaalt functietitels in alle Europese talen, eisen, wensen en zoekvragen per bron. Jij past aan."],
                  ["Zoeken", `In ${bronLijst.filter((b) => b.beschikbaar).map((b) => b.kort).join(", ") || "de bronnen"}. Kandidaten worden meteen beoordeeld.`],
                  ["Beslissen", "Jij keurt goed of af en controleert de concept-mail. Er wordt niets verstuurd."],
                ].map(([t, u], i) => (
                  <li key={t} className="step">
                    <span className="step__num" aria-hidden="true">{i + 1}</span>
                    <span style={{ display: "flex", flexDirection: "column" }}><span className="step__title">{t}</span><span className="step__text">{u}</span></span>
                  </li>
                ))}
              </ol>
            </section>
            {eerder.length > 0 && <EerdereZoekopdrachten lijst={eerder} />}
          </aside>
        </div>
      ) : (
        <div className="grid-main">
          <div className="stack">
            <section className="card card--pad stack" aria-labelledby="profiel-kop">
              <div className="row" style={{ justifyContent: "space-between" }}>
                <h1 id="profiel-kop" className="utrecht-heading-1" style={{ fontSize: 28 }}>Zoekprofiel</h1>
                <span className={`pill ${analyse.bron === "ai" ? "pill--accent" : "pill--warn"}`}>
                  {analyse.bron === "ai" ? `Gemaakt door AI · ${analyse.model}` : "Eenvoudige analyse (geen AI)"}
                </span>
              </div>
              {analyse.waarschuwing && <div className="aiwarn">{analyse.waarschuwing}</div>}
              <p className="muted" style={{ margin: 0 }}>Controleer en pas aan. Hiermee wordt gezocht en wordt elke kandidaat beoordeeld.</p>

              <div className="field">
                <label htmlFor="titel" className="utrecht-form-label label">Functietitel</label>
                <input id="titel" className="utrecht-textbox utrecht-textbox--html-input" value={plan.titel} onChange={(e) => zet("titel", e.target.value)} />
              </div>
              {plan.samenvatting && (
                <div className="field">
                  <label htmlFor="samenv" className="utrecht-form-label label">Wie zoeken we?</label>
                  <textarea id="samenv" className="utrecht-textarea utrecht-textarea--html-textarea" style={{ minHeight: 72 }} value={plan.samenvatting} onChange={(e) => zet("samenvatting", e.target.value)} />
                </div>
              )}
              <fieldset>
                <legend>Ervaring</legend>
                <div className="chips">
                  {ERVARING.map((v) => (
                    <label key={v.id} className="chip">
                      <input type="radio" name="ervaring" checked={plan.ervaring === v.id} onChange={() => zet("ervaring", v.id)} />
                      {v.label}
                    </label>
                  ))}
                </div>
              </fieldset>

              <div className="grid-2" style={{ gap: 24, alignItems: "start" }}>
                <TagEditor label="Harde eisen" waarden={plan.eisen} onChange={(w) => zet("eisen", w)} placeholder="Bijv. BIG-registratie" leeg="Geen eisen: de score wordt minder betrouwbaar." />
                <TagEditor label="Wensen (pluspunten)" waarden={plan.wensen} onChange={(w) => zet("wensen", w)} placeholder="Bijv. ervaring met leidinggeven" />
              </div>
              <TagEditor label="Werktalen (één is genoeg)" waarden={plan.talen} onChange={(w) => zet("talen", w)} placeholder="Bijv. Engels" compact />
              <TagEditor label="Functietitels in alle talen" help="Zo heet de functie in de verschillende landen. Hiermee zoeken de bronnen." waarden={plan.functietitels} onChange={(w) => zet("functietitels", w)} compact />

              <details>
                <summary>Zoekvragen per bron bekijken</summary>
                <div className="stack" style={{ paddingTop: 12 }}>
                  <TagEditor label="Onderwerpen voor publicaties (OpenAlex)" help="Leeg = OpenAlex wordt overgeslagen." waarden={plan.onderzoeksonderwerpen} onChange={(w) => zet("onderzoeksonderwerpen", w)} compact />
                  <TagEditor label="Engelse functietitels en trefwoorden (ORCID)" waarden={plan.functietitels_en} onChange={(w) => zet("functietitels_en", w)} compact />
                  <TagEditor label="GitHub-zoekvragen" help='Leeg = GitHub wordt overgeslagen. Bijv. "data engineer" in:bio language:python' waarden={plan.github} onChange={(w) => zet("github", w)} compact />
                  <fieldset className="stack-sm" style={{ gap: 8 }}>
                    <legend style={{ marginBottom: 0 }}>Zoekvragen voor LinkedIn-profielen</legend>
                    <ul className="qlijst">
                      {plan.web.map((v, i) => (
                        <li key={i}>
                          <span className="pill">{v.land || "EU"}</span>
                          <code className="mono">{v.q}</code>
                          <button type="button" className="linkbtn" aria-label="Zoekvraag verwijderen" onClick={() => zet("web", plan.web.filter((_, j) => j !== i))}><IconX size={14} /></button>
                        </li>
                      ))}
                    </ul>
                  </fieldset>
                </div>
              </details>
            </section>

            <section className="card card--pad stack" aria-labelledby="zoek-kop">
              <h2 id="zoek-kop">Zoeken</h2>
              <LandenKiezer landen={landLijst} gekozen={landen} onChange={setLanden} />

              <fieldset className="stack-sm">
                <legend>Bronnen</legend>
                <div className="bronnen">
                  {bronLijst.map((b) => (
                    <label key={b.id} className={`bron${bronnen.includes(b.id) ? " bron--aan" : ""}${!b.beschikbaar ? " bron--uit" : ""}`}>
                      <input type="checkbox" disabled={!b.beschikbaar} checked={bronnen.includes(b.id)}
                        onChange={() => setBronnen(bronnen.includes(b.id) ? bronnen.filter((x) => x !== b.id) : [...bronnen, b.id])} />
                      <span className="bron__tekst">
                        <strong>{b.kort}</strong>
                        <span className="small muted">{b.uitleg}</span>
                        {b.melding && <span className={`small ${b.beschikbaar ? "muted" : "bron__melding"}`}>{b.melding}</span>}
                      </span>
                    </label>
                  ))}
                </div>
              </fieldset>

              <fieldset className="stack-sm">
                <legend>Hoe grondig?</legend>
                <div className="diepte">
                  {DIEPTE.map((d) => (
                    <label key={d.id} className={`option${diepte === d.id ? " option--on" : ""}`}>
                      <input type="radio" name="diepte" checked={diepte === d.id} onChange={() => setDiepte(d.id)} />
                      <span style={{ display: "flex", flexDirection: "column", gap: 2 }}><strong>{d.titel}</strong><span className="small muted">{d.uitleg}</span></span>
                    </label>
                  ))}
                </div>
              </fieldset>

              <details>
                <summary>Meer instellingen</summary>
                <div className="stack-sm" style={{ paddingTop: 8 }}>
                  <div className="field" style={{ maxWidth: 260 }}>
                    <label htmlFor="max" className="utrecht-form-label label">Maximaal aantal kandidaten per bron</label>
                    <input id="max" type="number" min={5} max={1000} step={5} className="utrecht-textbox utrecht-textbox--html-input"
                      value={diepte} onChange={(e) => setDiepte(Math.max(5, Math.min(1000, Number(e.target.value) || 5)))} />
                  </div>
                  <label className="check">
                    <input type="checkbox" checked={gebruikAi} onChange={(e) => setGebruikAi(e.target.checked)} />
                    AI gebruiken om kandidaten te beoordelen en mails te schrijven
                  </label>
                </div>
              </details>

              <div className="divider row" style={{ paddingTop: 20, justifyContent: "space-between" }}>
                <button type="button" className="utrecht-button utrecht-button--subtle linkbtn" onClick={() => { setPlan(null); setAnalyse(null); }}>
                  <IconLeft size={16} />Andere vacature
                </button>
                <button type="button" className="utrecht-button utrecht-button--primary-action" onClick={start} disabled={startBezig || !bronnen.length}>
                  <IconSearch />{startBezig ? "Starten…" : `Zoeken in ${regioTekst}`}
                </button>
              </div>
            </section>
          </div>

          <aside className="stack">
            <section className="card card--pad-sm stack-sm" aria-labelledby="vt-kop">
              <h2 id="vt-kop" style={{ fontSize: 16 }}>Vacaturetekst</h2>
              <div className="vacaturetekst">{analyse.tekst}</div>
            </section>
            {eerder.length > 0 && <EerdereZoekopdrachten lijst={eerder} />}
          </aside>
        </div>
      )}
    </>
  );
}

function EerdereZoekopdrachten({ lijst }: { lijst: Zoekopdracht[] }) {
  return (
    <section className="card card--pad-sm" aria-labelledby="eerder-kop">
      <h2 id="eerder-kop" style={{ marginBottom: 8, fontSize: 16 }}>Eerdere zoekopdrachten</h2>
      {lijst.slice(0, 10).map((z) => (
        <Link key={z.id} href={`/zoekopdrachten/${z.id}`} className="linkrow">
          <span style={{ display: "flex", flexDirection: "column" }}>
            <span>{z.titel}</span>
            <span className="small muted">{tijd(z.aangemaakt)} · {z.tellingen.totaal} kandidaten</span>
          </span>
          <span className={STATUS_KLASSE[z.status]}>{STATUS_TEKST[z.status]}</span>
        </Link>
      ))}
    </section>
  );
}
