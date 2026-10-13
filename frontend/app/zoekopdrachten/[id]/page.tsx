"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { api, BronInfo, bronLinks, initialen, KandidaatKort, Land, STATUS_PILL, tijd, VraagResultaat, Zoekopdracht } from "@/lib/api";
import ScrapeMonitor from "@/components/ScrapeMonitor";
import { IconCheckSquare, IconExternal, IconRefresh, IconSearch, IconStop, IconTrash } from "@/components/Icons";

const PER_PAGINA = 25;

function bronKort(b: string, lijst: BronInfo[]) {
  return b.split(" + ").map((deel) => lijst.find((x) => x.label === deel)?.kort ?? deel).join(" + ");
}

export default function Resultaten() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [z, setZ] = useState<Zoekopdracht | null>(null);
  const [kand, setKand] = useState<KandidaatKort[]>([]);
  const [fout, setFout] = useState<string | null>(null);
  const [zoek, setZoek] = useState("");
  const [land, setLand] = useState("");
  const [match, setMatch] = useState("");
  const [status, setStatus] = useState("");
  const [bron, setBron] = useState("");
  const [bronLijst, setBronLijst] = useState<BronInfo[]>([]);
  const [landLijst, setLandLijst] = useState<Land[]>([]);
  const [sort, setSort] = useState("match");
  const [pagina, setPagina] = useState(1);
  // Zoeken met AI in de resultaten: het antwoord filtert de tabel.
  const [vraag, setVraag] = useState("");
  const [vraagTop, setVraagTop] = useState(100);
  const [vraagBezig, setVraagBezig] = useState(false);
  const [aiRes, setAiRes] = useState<VraagResultaat | null>(null);
  const aiMatch = useMemo(() => (aiRes ? new Map(aiRes.kandidaten.map((m, i) => [m.id, { plek: i, uitleg: m.uitleg }])) : null), [aiRes]);

  const laad = useCallback(async () => {
    try {
      const [zz, kk] = await Promise.all([api.zoekopdracht(id), api.kandidaten(id)]);
      setZ(zz);
      setKand(kk);
      setFout(null);
      return zz;
    } catch (e) {
      setFout((e as Error).message);
    }
  }, [id]);

  useEffect(() => {
    laad();
  }, [laad]);

  useEffect(() => {
    api.bronnen().then(setBronLijst).catch(() => {});
    api.landen().then(setLandLijst).catch(() => {});
  }, []);

  const bezig = z?.status === "bezig" || z?.status === "wachtrij";
  useEffect(() => {
    if (!bezig) return;
    const t = setInterval(laad, 2500);
    return () => clearInterval(t);
  }, [bezig, laad]);

  const landen = useMemo(() => Array.from(new Set(kand.map((k) => k.land).filter(Boolean))).sort(), [kand]);

  const gefilterd = useMemo(() => {
    let r = kand.filter((k) => {
      if (aiMatch && !aiMatch.has(k.id)) return false;
      const q = zoek.toLowerCase();
      if (q && !`${k.naam} ${k.headline} ${k.reden ?? ""}`.toLowerCase().includes(q)) return false;
      if (land && k.land !== land) return false;
      if (status && k.status !== status) return false;
      if (bron && !k.bron_type.split(" + ").includes(bron)) return false;
      if (match === "80" && (k.score ?? 0) < 80) return false;
      if (match === "60" && ((k.score ?? 0) < 60 || (k.score ?? 0) >= 80)) return false;
      if (match === "0" && (k.score ?? 0) >= 60) return false;
      if (match === "open" && !k.open_voor_werk) return false;
      return true;
    });
    if (sort === "land") r = [...r].sort((a, b) => (a.land ?? "").localeCompare(b.land ?? "") || (b.score ?? 0) - (a.score ?? 0));
    else if (sort === "nieuw") r = [...r].sort((a, b) => b.id - a.id);
    else if (aiMatch) r = [...r].sort((a, b) => aiMatch.get(a.id)!.plek - aiMatch.get(b.id)!.plek);
    else r = [...r].sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
    return r;
  }, [kand, zoek, land, match, status, bron, sort, aiMatch]);

  useEffect(() => setPagina(1), [zoek, land, match, status, bron, sort, aiMatch]);

  const vraagAi = async () => {
    setVraagBezig(true);
    setFout(null);
    try {
      setAiRes(await api.vraag(id, vraag.trim(), vraagTop));
    } catch (e) {
      setFout((e as Error).message);
    } finally {
      setVraagBezig(false);
    }
  };
  const paginas = Math.max(1, Math.ceil(gefilterd.length / PER_PAGINA));
  const zicht = gefilterd.slice((pagina - 1) * PER_PAGINA, pagina * PER_PAGINA);

  const opnieuw = async () => {
    await api.opnieuw(id).catch((e) => setFout(e.message));
    laad();
  };
  const stop = async () => {
    await api.stop(id);
    laad();
  };
  const verwijder = async () => {
    if (!window.confirm("Deze zoekopdracht en alle kandidaatgegevens definitief verwijderen?")) return;
    await api.verwijder(id);
    router.push("/");
  };

  if (!z) {
    return fout ? <div className="error">{fout}</div> : <p className="muted">Laden…</p>;
  }

  const eersteOpen = gefilterd.find((k) => k.status === "Nieuw") ?? gefilterd[0];

  return (
    <>
      <div className="topline">
        <div className="crumbs"><Link href="/">Zoekopdrachten</Link><span aria-hidden="true">/</span><span>{z.titel}</span></div>
      </div>
      <div className="pagehead">
        <div className="pagehead__text">
          <h1 className="utrecht-heading-1">{z.titel}</h1>
          <p className="sub">
            {z.landen.length ? (z.landen.length > 6 ? `${z.landen.length} landen` : z.landen.map((c) => landLijst.find((l) => l.code === c)?.naam ?? c).join(", ")) : "Heel Europa"}
            {" · "}{z.talen.join(" of ") || "alle talen"} · gestart op {tijd(z.gestart ?? z.aangemaakt)}
          </p>
        </div>
        <div className="row">
          {bezig ? (
            <button type="button" className="utrecht-button utrecht-button--secondary-action" onClick={stop}><IconStop />Stoppen</button>
          ) : (
            <button type="button" className="utrecht-button utrecht-button--secondary-action" onClick={opnieuw}><IconRefresh />Opnieuw zoeken</button>
          )}
          <button type="button" className="utrecht-button utrecht-button--secondary-action utrecht-button--danger iconbtn" onClick={verwijder} aria-label="Zoekopdracht verwijderen" title="Verwijderen (AVG)"><IconTrash /></button>
          <Link
            href={eersteOpen ? `/zoekopdrachten/${id}/beoordelen?k=${eersteOpen.id}` : "#"}
            className="utrecht-button utrecht-button--primary-action"
            aria-disabled={!eersteOpen}
          >
            <IconCheckSquare />Start beoordelen
          </Link>
        </div>
      </div>

      {fout && <div className="error">{fout}</div>}

      <div className="grid-4">
        <div className="card stat"><div className="stat__num">{z.tellingen.totaal}</div><div className="stat__label">Gevonden profielen</div></div>
        <div className="card stat"><div className="stat__num">{z.tellingen.sterk}</div><div className="stat__label">Sterke match (80% of hoger)</div></div>
        <div className="card stat"><div className="stat__num">{z.tellingen.open}</div><div className="stat__label">Nog te beoordelen</div></div>
        <div className="card stat"><div className="stat__num">{z.tellingen.goedgekeurd}</div><div className="stat__label">Goedgekeurd</div></div>
      </div>

      <ScrapeMonitor z={z} bronLijst={bronLijst} />

      {kand.length > 0 && (
        <section aria-label="Zoeken met AI" className="card card--pad-sm stack-sm">
          <form className="row" style={{ alignItems: "flex-end" }} onSubmit={(e) => { e.preventDefault(); vraagAi(); }}>
            <div className="field" style={{ flex: "1 1 360px" }}>
              <label htmlFor="ai-vraag" className="label">Zoek met AI in de resultaten</label>
              <input id="ai-vraag" className="utrecht-textbox utrecht-textbox--html-input" maxLength={500} value={vraag} onChange={(e) => setVraag(e.target.value)}
                placeholder="Bijvoorbeeld: wie werkt bij een overheid en kent SAS of Power BI?" />
            </div>
            <div className="field" style={{ width: 150 }}>
              <label htmlFor="ai-top" className="label">Doorzoek</label>
              <select id="ai-top" className="utrecht-select utrecht-select--html-select" value={vraagTop} onChange={(e) => setVraagTop(Number(e.target.value))}>
                {[50, 100, 250, 500].map((n) => <option key={n} value={n}>top {n}</option>)}
              </select>
            </div>
            <button type="submit" className="utrecht-button utrecht-button--primary-action" disabled={vraagBezig || vraag.trim().length < 3}>
              <IconSearch />{vraagBezig ? "AI leest de profielen…" : "Vraag de AI"}
            </button>
          </form>
          {aiRes ? (
            <div className="row" style={{ justifyContent: "space-between" }}>
              <p style={{ margin: 0, flex: "1 1 400px" }}>
                {aiRes.antwoord} <span className="small muted">{aiRes.kandidaten.length} van de beste {aiRes.doorzocht} kandidaten · {aiRes.model}</span>
              </p>
              <button type="button" className="utrecht-button utrecht-button--secondary-action btn--sm" onClick={() => setAiRes(null)}>Toon alle kandidaten</button>
            </div>
          ) : (
            <p className="help" style={{ margin: 0 }}>De AI leest de beste kandidaten (zonder afgewezen) en filtert de lijst hieronder. Namen gaan niet naar de AI.</p>
          )}
        </section>
      )}

      <section aria-label="Kandidaten" className="card" style={{ overflow: "hidden" }}>
        <div className="toolbar">
          <div style={{ position: "relative", width: 240 }}>
            <label htmlFor="zoek" className="sr-only">Zoek kandidaat</label>
            <span style={{ position: "absolute", left: 14, top: 15, color: "var(--muted)", display: "flex" }}><IconSearch /></span>
            <input id="zoek" type="search" className="utrecht-textbox utrecht-textbox--html-input" style={{ paddingLeft: 42 }} placeholder="Zoek op naam of functie" value={zoek} onChange={(e) => setZoek(e.target.value)} />
          </div>
          <label htmlFor="f-land" className="sr-only">Land</label>
          <select id="f-land" className="utrecht-select utrecht-select--html-select" style={{ width: 140 }} value={land} onChange={(e) => setLand(e.target.value)}>
            <option value="">Alle landen</option>
            {landen.map((l) => <option key={l}>{l}</option>)}
          </select>
          <label htmlFor="f-match" className="sr-only">Match</label>
          <select id="f-match" className="utrecht-select utrecht-select--html-select" style={{ width: 140 }} value={match} onChange={(e) => setMatch(e.target.value)}>
            <option value="">Alle scores</option>
            <option value="80">80% of hoger</option>
            <option value="60">60 – 79%</option>
            <option value="0">Onder 60%</option>
            <option value="open">Open voor werk</option>
          </select>
          <label htmlFor="f-status" className="sr-only">Status</label>
          <select id="f-status" className="utrecht-select utrecht-select--html-select" style={{ width: 150 }} value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">Alle statussen</option>
            <option>Nieuw</option><option>Goedgekeurd</option><option>Twijfel</option><option>Afgewezen</option>
          </select>
          <label htmlFor="f-bron" className="sr-only">Bron</label>
          <select id="f-bron" className="utrecht-select utrecht-select--html-select" style={{ width: 150 }} value={bron} onChange={(e) => setBron(e.target.value)}>
            <option value="">Alle bronnen</option>
            {bronLijst.map((b) => <option key={b.id} value={b.label}>{b.kort}</option>)}
          </select>
          <div className="row" style={{ marginLeft: "auto", gap: 8 }}>
            <label htmlFor="sort" className="small muted">Sorteer op</label>
            <select id="sort" className="utrecht-select utrecht-select--html-select" style={{ width: 140 }} value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="match">Beste match</option>
              <option value="nieuw">Nieuwste</option>
              <option value="land">Land</option>
            </select>
          </div>
        </div>
        {kand.length === 0 ? (
          <div className="empty">{bezig ? "Er wordt gezocht. Kandidaten verschijnen hier zodra ze binnenkomen." : "Geen kandidaten gevonden."}</div>
        ) : (
          <table className="utrecht-table utrecht-table--html-table">
            <thead>
              <tr>
                <th scope="col">Kandidaat</th>
                <th scope="col">Land</th>
                <th scope="col">Match</th>
                <th scope="col">{aiMatch ? "Waarom (AI)" : "Belangrijkste reden"}</th>
                <th scope="col">Bron</th>
                <th scope="col">Status</th>
                <th scope="col"><span className="sr-only">Actie</span></th>
              </tr>
            </thead>
            <tbody>
              {zicht.map((k) => (
                <tr key={k.id}>
                  <td>
                    <div className="person">
                      <div className="avatar">{k.prive ? "?" : initialen(k.naam)}</div>
                      <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                        <span className="person__name">{k.naam}{k.open_voor_werk ? <span className="pill pill--accent" style={{ marginLeft: 8 }}>open voor werk</span> : null}</span>
                        <span className="person__role">{k.headline}</span>
                      </div>
                    </div>
                  </td>
                  <td>{k.land}</td>
                  <td>
                    {k.score == null ? <span className="small muted">analyseren…</span> : (
                      <div className="row" style={{ gap: 10, flexWrap: "nowrap" }}>
                        <div className="bar"><div style={{ width: `${k.score}%` }} /></div>
                        <strong>{k.score}%</strong>
                      </div>
                    )}
                  </td>
                  <td style={{ maxWidth: 340, lineHeight: 1.45 }} className="small">{aiMatch?.get(k.id)?.uitleg ?? k.reden}</td>
                  <td className="small">
                    <span className="bronlinks">
                      {bronLinks(k).map((b) => (
                        <a key={b.url} href={b.url} target="_blank" rel="noreferrer" title={`Profiel openen: ${b.label}`}>
                          {bronKort(b.label, bronLijst)}<IconExternal size={12} />
                        </a>
                      ))}
                    </span>
                  </td>
                  <td><span className={STATUS_PILL[k.status]}>{k.status}</span></td>
                  <td style={{ textAlign: "right" }}>
                    <Link className="utrecht-button utrecht-button--secondary-action btn--sm" href={`/zoekopdrachten/${id}/beoordelen?k=${k.id}`}>Bekijk</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div className="pager">
          <span className="small muted">{zicht.length} van {gefilterd.length} getoond</span>
          <div className="row" style={{ gap: 8 }}>
            <button type="button" className="utrecht-button utrecht-button--secondary-action btn--sm" disabled={pagina <= 1} onClick={() => setPagina(pagina - 1)}>Vorige</button>
            <span className="small muted">Pagina {pagina} van {paginas}</span>
            <button type="button" className="utrecht-button utrecht-button--secondary-action btn--sm" disabled={pagina >= paginas} onClick={() => setPagina(pagina + 1)}>Volgende</button>
          </div>
        </div>
      </section>
    </>
  );
}
