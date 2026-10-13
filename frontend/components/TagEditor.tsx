"use client";

import { useId, useState } from "react";
import { IconPlus, IconX } from "./Icons";

// Lijst met verwijderbare tags plus een invoerveld om er een toe te voegen.
export default function TagEditor({ label, help, waarden, onChange, placeholder, leeg, compact }: {
  label: string;
  help?: string;
  waarden: string[];
  onChange: (w: string[]) => void;
  placeholder?: string;
  leeg?: string;
  compact?: boolean;
}) {
  const id = useId();
  const [nieuw, setNieuw] = useState("");
  const voegToe = () => {
    const delen = nieuw.split(/\n|;/).map((x) => x.trim()).filter(Boolean);
    const lager = waarden.map((w) => w.toLowerCase());
    const erbij = delen.filter((d) => !lager.includes(d.toLowerCase()));
    if (erbij.length) onChange([...waarden, ...erbij]);
    setNieuw("");
  };
  return (
    <fieldset className="stack-sm" style={{ gap: 8 }}>
      <legend style={{ marginBottom: 0 }}>{label}</legend>
      {help && <span className="help">{help}</span>}
      <ul className={`tags${compact ? " tags--compact" : ""}`} style={{ listStyle: "none", margin: 0, padding: 0 }}>
        {waarden.map((w) => (
          <li key={w} className="tag">
            {w}
            <button type="button" aria-label={`Verwijderen: ${w}`} onClick={() => onChange(waarden.filter((x) => x !== w))}><IconX size={14} /></button>
          </li>
        ))}
        {waarden.length === 0 && <li className="small muted">{leeg ?? "Nog niets."}</li>}
      </ul>
      <div className="row" style={{ flexWrap: "nowrap", gap: 8 }}>
        <label htmlFor={id} className="sr-only">{label} toevoegen</label>
        <input id={id} className="utrecht-textbox utrecht-textbox--html-input input--sm" placeholder={placeholder ?? "Toevoegen…"}
          value={nieuw} onChange={(e) => setNieuw(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); voegToe(); } }} />
        <button type="button" className="utrecht-button utrecht-button--secondary-action btn--sm" onClick={voegToe} disabled={!nieuw.trim()}>
          <IconPlus size={16} />Toevoegen
        </button>
      </div>
    </fieldset>
  );
}
