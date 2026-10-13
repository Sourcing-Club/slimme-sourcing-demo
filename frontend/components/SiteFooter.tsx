"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiStatus, BronInfo } from "@/lib/api";
import { useMagLaden } from "@/components/Inlogpoort";

export default function SiteFooter() {
  const [status, setStatus] = useState<ApiStatus | null>(null);
  const [bronnen, setBronnen] = useState<BronInfo[]>([]);
  const [offline, setOffline] = useState(false);
  const magLaden = useMagLaden();

  useEffect(() => {
    if (!magLaden) return;
    let actief = true;
    const laad = async () => {
      try {
        const s = await api.status();
        if (!actief) return;
        setStatus(s);
        setOffline(false);
      } catch {
        if (actief) setOffline(true);
      }
    };
    laad();
    api.bronnen().then(setBronnen).catch(() => {});
    const t = setInterval(laad, 15000);
    return () => {
      actief = false;
      clearInterval(t);
    };
  }, [magLaden]);

  const regel = (klasse: string, tekst: string, titel?: string) => (
    <li className="voet__status" title={titel} key={tekst}>
      <span className={`dot ${klasse}`} aria-hidden="true" />
      {tekst}
    </li>
  );

  return (
    <footer className="voet">
      <div className="wrap">
        <div>
          <h2>Slimme Sourcing</h2>
          <p>
            Zoekt kandidaten in heel Europa via open API&apos;s en openbare profielen. Er wordt nooit automatisch iets verstuurd:
            jij beoordeelt elke kandidaat en elke mail. Gegevens worden na {status?.bewaartermijn_dagen ?? 30} dagen automatisch verwijderd.
          </p>
        </div>
        <div>
          <h2>Systeemstatus</h2>
          <ul aria-live="polite">
            {regel(offline ? "dot--bad" : "dot--ok", offline ? "Backend niet bereikbaar" : "Backend verbonden")}
            {regel(
              status?.ai_beschikbaar ? "dot--ok" : "dot--warn",
              status ? (status.ai_beschikbaar ? `AI: ${status.ai.model_slim} / ${status.ai.model}` : "AI uit: regels") : "AI: …",
              status?.ai.melding ?? status?.ai.label,
            )}
          </ul>
        </div>
        <div>
          <h2>Bronnen</h2>
          <ul>
            {bronnen.map((b) => regel(b.beschikbaar ? "dot--ok" : "dot--warn", `${b.kort}${b.beschikbaar ? "" : " (niet ingesteld)"}`, b.melding ?? undefined))}
            <li><Link href="/bronnen">Instellingen bekijken</Link></li>
          </ul>
        </div>
      </div>
    </footer>
  );
}
