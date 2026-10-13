"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { api, bronLinks, EisResultaat, EisStatus, initialen, Kandidaat, KandidaatKort, Status, tijd, Zoekopdracht } from "@/lib/api";
import { IconAlert, IconCheck, IconExternal, IconHelp, IconLeft, IconMinus, IconRefresh, IconRight, IconX } from "@/components/Icons";

const EIS_STIJL: Record<EisStatus, { bg: string; fg: string; icoon: React.ReactNode; pill: string }> = {
  Voldaan: { bg: "var(--ok-bg)", fg: "var(--ok)", icoon: <IconCheck size={14} />, pill: "pill pill--ok" },
  Deels: { bg: "var(--warn-bg)", fg: "var(--warn)", icoon: <IconMinus size={14} />, pill: "pill pill--warn" },
  Onbekend: { bg: "var(--neutral-bg)", fg: "#3E4750", icoon: <IconHelp size={14} />, pill: "pill" },
  "Niet voldaan": { bg: "var(--bad-bg)", fg: "var(--bad)", icoon: <IconX size={14} />, pill: "pill pill--bad" },
};

function Beoordelen() {
  const { id } = useParams<{ id: string }>();
  const zoekParams = useSearchParams();
  const router = useRouter();
  const [z, setZ] = useState<Zoekopdracht | null>(null);
  const [lijst, setLijst] = useState<KandidaatKort[]>([]);
  const [k, setK] = useState<Kandidaat | null>(null);
  const [notitie, setNotitie] = useState("");
  const [onderwerp, setOnderwerp] = useState("");
  const [bericht, setBericht] = useState("");
  const [taal, setTaal] = useState("en");
  const [toon, setToon] = useState("pers");
  const [mailBezig, setMailBezig] = useState(false);
  const [fout, setFout] = useState<string | null>(null);
  const [opgeslagen, setOpgeslagen] = useState<string | null>(null);

  const kid = zoekParams.get("k");

  const laadLijst = useCallback(async () => {
    const [zz, kk] = await Promise.all([api.zoekopdracht(id), api.kandidaten(id)]);
    setZ(zz);
    setLijst(kk);
    return kk;
  }, [id]);

  useEffect(() => {
    laadLijst().then((kk) => {
      if (!kid && kk.length) {
        const eerste = kk.find((x) => x.status === "Nieuw") ?? kk[0];
        router.replace(`/zoekopdrachten/${id}/beoordelen?k=${eerste.id}`);
      }
    }).catch((e) => setFout(e.message));
  }, [laadLijst, kid, id, router]);

  useEffect(() => {
    if (!kid) return;
    api.kandidaat(kid).then((kk) => {
      setK(kk);
      setNotitie(kk.notitie ?? "");
      setOnderwerp(kk.mail_onderwerp ?? "");
      setBericht(kk.mail_tekst ?? "");
      setTaal(kk.mail_taal ?? "en");
      setToon(kk.mail_toon ?? "pers");
      setOpgeslagen(null);
    }).catch((e) => setFout(e.message));
  }, [kid]);

  const index = useMemo(() => lijst.findIndex((x) => String(x.id) === kid), [lijst, kid]);
  const beoordeeld = lijst.filter((x) => x.status !== "Nieuw").length;

  const ga = (kk?: KandidaatKort) => kk && router.push(`/zoekopdrachten/${id}/beoordelen?k=${kk.id}`);

  const bewaar = async (velden: Partial<Kandidaat>, label = "Opgeslagen") => {
    if (!k) return;
    try {
      const nieuw = await api.bijwerken(k.id, velden);
      setK(nieuw);
      setOpgeslagen(label);
    } catch (e) {
      setFout((e as Error).message);
    }
  };

  const besluit = async (status: Status) => {
    if (!k) return;
    await bewaar({ status, notitie, mail_onderwerp: onderwerp, mail_tekst: bericht }, `Status: ${status}`);
    const kk = await laadLijst();
    const volgende = kk.slice(index + 1).find((x) => x.status === "Nieuw") ?? kk.find((x) => x.status === "Nieuw");
    if (volgende) ga(volgende);
  };

  const nieuweMail = async () => {
    if (!k) return;
    setMailBezig(true);
    try {
      const r = await api.mail(k.id, taal, toon);
      setK(r);
      setOnderwerp(r.mail_onderwerp);
      setBericht(r.mail_tekst);
      setOpgeslagen(r.mail_bron === "ai" ? "Nieuwe mail door AI" : "Nieuwe mail uit sjabloon");
    } catch (e) {
      setFout((e as Error).message);
    } finally {
      setMailBezig(false);
    }
  };

  useEffect(() => {
    const toets = (e: KeyboardEvent) => {
      const doel = e.target as HTMLElement;
      if (e.ctrlKey || e.metaKey || e.altKey || ["INPUT", "TEXTAREA", "SELECT"].includes(doel.tagName)) return;
      const t = e.key.toLowerCase();
      if (t === "a") besluit("Goedgekeurd");
      else if (t === "t") besluit("Twijfel");
      else if (t === "x") besluit("Afgewezen");
      else if (e.key === "ArrowRight" || t === "j") ga(lijst[index + 1]);
      else if (e.key === "ArrowLeft" || t === "k") ga(lijst[index - 1]);
      else return;
      e.preventDefault();
    };
    window.addEventListener("keydown", toets);
    return () => window.removeEventListener("keydown", toets);
  });

  if (!z) return fout ? <div className="error">{fout}</div> : <p className="muted">Laden…</p>;

  const links = k ? bronLinks(k) : [];
  const eisen = (k?.eis_resultaten ?? []).filter((r) => r.soort !== "wens");
  const wensen = (k?.eis_resultaten ?? []).filter((r) => r.soort === "wens");
  const eisRij = (r: EisResultaat, i: number) => {
    const s = EIS_STIJL[r.status] ?? EIS_STIJL.Onbekend;
    return (
      <div className="req" key={i}>
        <div className="req__icon" style={{ background: s.bg, color: s.fg }}>{s.icoon}</div>
        <div className="req__body"><span className="req__eis">{r.eis}</span><span className="req__uitleg">{r.uitleg}</span></div>
        <span className={s.pill}>{r.status}</span>
      </div>
    );
  };

  return (
    <>
      <div className="topline">
        <div className="crumbs"><Link href={`/zoekopdrachten/${id}`}>{z.titel}</Link><span aria-hidden="true">/</span><span>Beoordelen</span></div>
      </div>
      <div className="pagehead">
        <div className="pagehead__text">
          <h1 className="utrecht-heading-1">Kandidaat beoordelen</h1>
          <div className="row" style={{ gap: 12 }}>
            <div className="progress" style={{ width: 200 }}><div style={{ width: `${lijst.length ? (beoordeeld / lijst.length) * 100 : 0}%` }} /></div>
            <span className="small muted">{beoordeeld} van {lijst.length} beoordeeld</span>
          </div>
        </div>
        <div className="row" style={{ gap: 8 }}>
          <button type="button" className="utrecht-button utrecht-button--secondary-action iconbtn" aria-label="Vorige kandidaat" disabled={index <= 0} onClick={() => ga(lijst[index - 1])}><IconLeft /></button>
          <button type="button" className="utrecht-button utrecht-button--secondary-action iconbtn" aria-label="Volgende kandidaat" disabled={index < 0 || index >= lijst.length - 1} onClick={() => ga(lijst[index + 1])}><IconRight /></button>
        </div>
      </div>

      {fout && <div className="error">{fout}</div>}

      <div className="review">
        <section className="card queue" aria-labelledby="wr-kop">
          <h2 id="wr-kop">Wachtrij</h2>
          {lijst.map((q) => (
            <Link key={q.id} href={`/zoekopdrachten/${id}/beoordelen?k=${q.id}`} className="queue__item" aria-current={String(q.id) === kid ? "true" : undefined}>
              <div className="avatar" style={{ width: 32, height: 32, fontSize: 12 }}>{q.prive ? "?" : initialen(q.naam)}</div>
              <div className="queue__meta">
                <span className="queue__name">{q.naam}</span>
                <span className="queue__st" style={{ color: q.status === "Goedgekeurd" ? "var(--ok)" : q.status === "Afgewezen" ? "var(--bad)" : q.status === "Twijfel" ? "var(--warn)" : undefined }}>{String(q.id) === kid ? "Nu bezig" : q.status}</span>
              </div>
              <span className="queue__m">{q.score ?? "–"}%</span>
            </Link>
          ))}
        </section>

        {!k ? <div className="card card--pad muted">Kies een kandidaat.</div> : (
          <section className="card card--pad stack" aria-labelledby="prof-naam" style={{ gap: 20 }}>
            <div className="row" style={{ gap: 16, flexWrap: "nowrap", alignItems: "flex-start" }}>
              <div className="avatar avatar--lg">{k.prive ? "?" : initialen(k.naam)}</div>
              <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 4 }}>
                <h2 id="prof-naam" style={{ fontFamily: "var(--serif)", fontSize: 26 }}>{k.naam}</h2>
                <span className="muted">{k.headline} · {[k.stad, k.land].filter(Boolean).join(", ")}</span>
                {k.open_voor_werk ? <span className="pill pill--accent" style={{ alignSelf: "flex-start" }}>Open voor werk</span> : null}
              </div>
              <div style={{ textAlign: "right", display: "flex", flexDirection: "column" }}>
                <span style={{ fontFamily: "var(--serif)", fontSize: 32, fontWeight: 600, color: "var(--accent)" }}>{k.score ?? "–"}%</span>
                <span className="small muted">match met de vacature</span>
              </div>
            </div>

            <div className="aiwarn">
              <span style={{ color: "var(--warn)", display: "flex" }}><IconAlert /></span>
              <span>
                Dit profiel is automatisch samengesteld uit {links.length > 1 ? `${links.length} bronnen` : "één bron"} en beoordeeld door{" "}
                {k.beoordeeld_door === "ai" ? "een AI-model" : "vaste regels (geen AI)"}. Open het profiel en controleer de gegevens voordat je contact opneemt.
              </span>
            </div>

            <div>
              <h3 style={{ fontSize: 16, marginBottom: 4 }}>Waarom deze kandidaat?</h3>
              {eisen.length === 0 && wensen.length === 0 && <p className="small muted">Nog niet beoordeeld of geen eisen opgegeven.</p>}
              {eisen.map(eisRij)}
              {wensen.length > 0 && <h4 className="small muted" style={{ margin: "12px 0 0", textTransform: "uppercase", letterSpacing: ".05em" }}>Wensen</h4>}
              {wensen.map(eisRij)}
            </div>

            {k.samenvatting && (
              <div className="stack-sm" style={{ gap: 4 }}>
                <h3 style={{ fontSize: 16 }}>Samenvatting</h3>
                <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55 }}>{k.samenvatting}</p>
              </div>
            )}

            <div className="stack" style={{ gap: 20 }}>
              <div className="stack-sm">
                <h3 style={{ fontSize: 16 }}>Loopbaan</h3>
                <div className="timeline">
                  {k.ervaring.length === 0 && k.opleiding.length === 0 && <span className="small muted">Geen loopbaan in de bron. Bekijk het profiel zelf.</span>}
                  {k.ervaring.map((e, i) => (
                    <div key={i}><span>{e.start_jaar ?? "?"} – {e.eind_jaar ?? "nu"}</span><span><strong>{e.titel}</strong>, {e.bedrijf}</span></div>
                  ))}
                  {k.opleiding.map((o, i) => (
                    <div key={`o${i}`}><span>{o.eind_jaar ?? ""}</span><span>{o.graad}, {o.instelling}</span></div>
                  ))}
                  {k.prive ? <span className="small muted">Privéprofiel: geen loopbaan zichtbaar.</span> : null}
                </div>
              </div>
              <div className="stack-sm">
                <h3 style={{ fontSize: 16 }}>Talen en vaardigheden</h3>
                <div className="small">{k.talen.map((t) => `${t.taal} ${t.niveau}`).join(" · ") || "–"}</div>
                <div className="tags">{k.vaardigheden.slice(0, 10).map((v) => <span key={v.naam} className="pill">{v.naam}</span>)}</div>
                <h3 style={{ fontSize: 16, marginTop: 8 }}>Bronnen</h3>
                {links.map((b) => (
                  <a key={b.url} href={b.url} target="_blank" rel="noreferrer" className="utrecht-button utrecht-button--secondary-action btn--sm" style={{ alignSelf: "flex-start" }}>
                    <IconExternal size={14} />{b.label}
                  </a>
                ))}
                <span className="small muted">geraadpleegd op {tijd(k.opgehaald)}</span>
                {k.email && <span className="small">E-mail (door de persoon zelf openbaar gemaakt): <a href={`mailto:${k.email}`}>{k.email}</a></span>}
              </div>
            </div>

            <div className="field">
              <label htmlFor="notitie" className="utrecht-form-label label">Jouw notitie <span className="muted" style={{ fontWeight: 400 }}>(optioneel)</span></label>
              <textarea id="notitie" className="utrecht-textarea utrecht-textarea--html-textarea" rows={2} style={{ minHeight: 64 }} placeholder="Bijvoorbeeld: eerst vragen naar taalcursus"
                value={notitie} onChange={(e) => setNotitie(e.target.value)} onBlur={() => notitie !== k.notitie && bewaar({ notitie }, "Notitie opgeslagen")} />
            </div>
          </section>
        )}

        {k && (
          <section className="card card--pad stack" aria-labelledby="mail-kop" style={{ gap: 16 }}>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <h2 id="mail-kop">Concept-benaderingsmail</h2>
              <span className="small muted">Sjabloon tot je de AI vraagt</span>
            </div>
            <div className="grid-2">
              <div className="field">
                <label htmlFor="taal" className="utrecht-form-label label">Taal</label>
                <select id="taal" className="utrecht-select utrecht-select--html-select" value={taal} onChange={(e) => setTaal(e.target.value)}>
                  <option value="en">Engels</option><option value="nl">Nederlands</option><option value="de">Duits</option><option value="fr">Frans</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor="toon" className="utrecht-form-label label">Toon</label>
                <select id="toon" className="utrecht-select utrecht-select--html-select" value={toon} onChange={(e) => setToon(e.target.value)}>
                  <option value="pers">Persoonlijk</option><option value="form">Formeel</option>
                </select>
              </div>
            </div>
            <div className="field">
              <label htmlFor="onderwerp" className="utrecht-form-label label">Onderwerp</label>
              <input id="onderwerp" className="utrecht-textbox utrecht-textbox--html-input" value={onderwerp} onChange={(e) => setOnderwerp(e.target.value)}
                onBlur={() => onderwerp !== k.mail_onderwerp && bewaar({ mail_onderwerp: onderwerp })} />
            </div>
            <div className="field">
              <label htmlFor="bericht" className="utrecht-form-label label">Bericht</label>
              <textarea id="bericht" className="utrecht-textarea utrecht-textarea--html-textarea" style={{ minHeight: 280 }} value={bericht} onChange={(e) => setBericht(e.target.value)}
                onBlur={() => bericht !== k.mail_tekst && bewaar({ mail_tekst: bericht })} />
            </div>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <button type="button" className="utrecht-button utrecht-button--secondary-action btn--sm" onClick={nieuweMail} disabled={mailBezig}><IconRefresh size={16} />{mailBezig ? "Bezig…" : "Persoonlijk maken met AI"}</button>
              <label className="check">
                <input type="checkbox" checked={!!k.mail_gecontroleerd} onChange={(e) => bewaar({ mail_gecontroleerd: e.target.checked ? 1 : 0 } as Partial<Kandidaat>, e.target.checked ? "Gecontroleerd" : "Niet gecontroleerd")} />
                Ik heb de tekst gecontroleerd
              </label>
            </div>
            <div className="divider" style={{ paddingTop: 16, display: "flex", flexDirection: "column", gap: 10 }}>
              <div className="decide">
                <button type="button" className="utrecht-button utrecht-button--secondary-action utrecht-button--danger" onClick={() => besluit("Afgewezen")}>Afwijzen</button>
                <button type="button" className="utrecht-button utrecht-button--secondary-action" onClick={() => besluit("Twijfel")}>Twijfel</button>
                <button type="button" className="utrecht-button utrecht-button--primary-action" onClick={() => besluit("Goedgekeurd")}>Goedkeuren</button>
              </div>
              <p className="note">Huidige status: <strong>{k.status}</strong>{opgeslagen ? ` · ${opgeslagen}` : ""}. Er wordt niets automatisch verstuurd. Goedgekeurde kandidaten komen in de Word-export.</p>
              <p className="note">Sneltoetsen: <kbd>A</kbd> goedkeuren · <kbd>T</kbd> twijfel · <kbd>X</kbd> afwijzen · <kbd>←</kbd> <kbd>→</kbd> vorige/volgende</p>
            </div>
          </section>
        )}
      </div>
    </>
  );
}

export default function Pagina() {
  return (
    <Suspense fallback={<p className="muted">Laden…</p>}>
      <Beoordelen />
    </Suspense>
  );
}
