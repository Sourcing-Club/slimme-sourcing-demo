"use client";

import { useState } from "react";
import { Land } from "@/lib/api";
import { IconGlobe } from "./Icons";

const REGIO_VOLGORDE = ["West", "Centraal", "Noord", "Zuid", "Zuidoost", "Oost"];
const REGIO_NAAM: Record<string, string> = {
  West: "West-Europa", Centraal: "Centraal-Europa", Noord: "Noord-Europa en Baltische staten",
  Zuid: "Zuid-Europa", Zuidoost: "Zuidoost-Europa en Balkan", Oost: "Oost-Europa",
};

// Leeg = heel Europa. Anders de gekozen ISO-codes.
export default function LandenKiezer({ landen, gekozen, onChange }: { landen: Land[]; gekozen: string[]; onChange: (c: string[]) => void }) {
  const [open, setOpen] = useState(gekozen.length > 0);
  const heel = gekozen.length === 0;
  const wissel = (c: string) => onChange(gekozen.includes(c) ? gekozen.filter((x) => x !== c) : [...gekozen, c]);
  const regios = REGIO_VOLGORDE.map((r) => ({ r, lijst: landen.filter((l) => l.regio === r) })).filter((x) => x.lijst.length);

  return (
    <fieldset className="stack-sm">
      <legend>Waar zoeken?</legend>
      <div className="seg" role="radiogroup" aria-label="Regio">
        <button type="button" role="radio" aria-checked={heel} className="seg__opt" onClick={() => { onChange([]); setOpen(false); }}>
          <IconGlobe size={18} />Heel Europa <span className="muted small">({landen.length} landen)</span>
        </button>
        <button type="button" role="radio" aria-checked={!heel && gekozen.length === landen.filter((l) => l.eu).length && gekozen.every((c) => landen.find((l) => l.code === c)?.eu)}
          className="seg__opt" onClick={() => { onChange(landen.filter((l) => l.eu).map((l) => l.code)); setOpen(true); }}>
          Alleen EU
        </button>
        <button type="button" role="radio" aria-checked={!heel && !(gekozen.length === landen.filter((l) => l.eu).length)} className="seg__opt" onClick={() => setOpen(true)}>
          Zelf kiezen{!heel ? ` (${gekozen.length})` : ""}
        </button>
      </div>
      {open && (
        <div className="regios">
          {regios.map(({ r, lijst }) => {
            const alle = lijst.every((l) => gekozen.includes(l.code));
            return (
              <div key={r} className="regio">
                <div className="row" style={{ justifyContent: "space-between", gap: 8 }}>
                  <span className="regio__kop">{REGIO_NAAM[r] ?? r}</span>
                  <button type="button" className="linkbtn" onClick={() => onChange(alle ? gekozen.filter((c) => !lijst.some((l) => l.code === c)) : Array.from(new Set([...gekozen, ...lijst.map((l) => l.code)])))}>
                    {alle ? "geen" : "alle"}
                  </button>
                </div>
                <div className="chips chips--sm">
                  {lijst.map((l) => (
                    <label key={l.code} className="chip chip--sm">
                      <input type="checkbox" checked={gekozen.includes(l.code)} onChange={() => wissel(l.code)} />
                      {l.naam}
                    </label>
                  ))}
                </div>
              </div>
            );
          })}
          {!heel && <button type="button" className="linkbtn" onClick={() => { onChange([]); setOpen(false); }}>Terug naar heel Europa</button>}
        </div>
      )}
    </fieldset>
  );
}
