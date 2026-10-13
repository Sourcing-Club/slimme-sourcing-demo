"use client";

import { usePathname } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { api, Gebruiker, inlogUrl } from "@/lib/api";

const InlogContext = createContext<{ gebruiker: Gebruiker | null; magLaden: boolean }>({ gebruiker: null, magLaden: false });

/** De ingelogde gebruiker, of null als dat (nog) niet bekend is of de backend offline is. */
export const useGebruiker = () => useContext(InlogContext).gebruiker;

/** Mag dit onderdeel de backend al aanroepen? Niet zolang inloggen verplicht is en je nog niet bent ingelogd. */
export const useMagLaden = () => useContext(InlogContext).magLaden;

// Controleert bij het laden of je bent ingelogd. Staat Entra ID aan en ben je dat niet,
// dan ga je meteen naar het Microsoft-inlogscherm. /inloggen is altijd bereikbaar.
export default function Inlogpoort({ children }: { children: React.ReactNode }) {
  const pad = usePathname();
  const vrij = pad === "/inloggen";
  const [gebruiker, setGebruiker] = useState<Gebruiker | null>(null);
  const [klaar, setKlaar] = useState(false);

  useEffect(() => {
    api
      .ik()
      .then((ik) => {
        if (ik.verplicht && !ik.ingelogd && !vrij) {
          window.location.assign(inlogUrl());
          return;
        }
        setGebruiker(ik);
        setKlaar(true);
      })
      // Backend offline: de pagina's laten zelf zien dat de backend niet bereikbaar is.
      .catch(() => setKlaar(true));
  }, [vrij]);

  const magLaden = klaar && (!gebruiker?.verplicht || gebruiker.ingelogd);
  return <InlogContext.Provider value={{ gebruiker, magLaden }}>{children}</InlogContext.Provider>;
}

/** Toont de pagina pas als die de backend mag aanroepen. Anders laadt hij eerst leeg en stuurt de eerste aanroep je alsnog door. */
export function AlleenIngelogd({ children }: { children: React.ReactNode }) {
  const pad = usePathname();
  const magLaden = useMagLaden();
  if (magLaden || pad === "/inloggen") return children;
  return <p className="muted" role="status">Inloggen controleren…</p>;
}
