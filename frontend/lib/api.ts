// Types en fetch-hulpjes voor de Python-backend (via de /api-rewrite).

export type Status = "Nieuw" | "Goedgekeurd" | "Twijfel" | "Afgewezen";
export type EisStatus = "Voldaan" | "Deels" | "Onbekend" | "Niet voldaan";

export interface Instellingen {
  max_per_bron: number;
  gebruik_ai: boolean;
  bronnen: string[];
}

export interface Tellingen {
  totaal: number;
  sterk: number;
  open: number;
  goedgekeurd: number;
  twijfel: number;
  afgewezen: number;
  geanalyseerd: number;
}

export type BronStatus = "wachtrij" | "bezig" | "klaar" | "fout" | "overgeslagen" | "gestopt";

export interface Voortgang {
  verzoeken?: number;
  gevonden?: number;
  geanalyseerd?: number;
  fouten?: number;
  rate_limits?: number;
  bytes?: number;
  samengevoegd?: number;
  bronnen?: Record<string, { status: BronStatus; kandidaten: number; melding: string | null }>;
}

export interface BronInfo {
  id: string;
  label: string;
  kort: string;
  uitleg: string;
  website: string;
  standaard_aan: boolean;
  beschikbaar: boolean;
  melding: string | null;
}

export interface Land {
  code: string;
  naam: string;
  engels: string;
  regio: string;
  eu: boolean;
}

export interface Zoekplan {
  titel: string;
  samenvatting: string;
  ervaring: "start" | "ervaren" | "senior";
  functietitels: string[];
  functietitels_en: string[];
  trefwoorden: string[];
  eisen: string[];
  wensen: string[];
  talen: string[];
  landen: string[];
  onderzoeksonderwerpen: string[];
  github: string[];
  web: { land: string; q: string }[];
}

export interface Analyse {
  tekst: string;
  plan: Zoekplan;
  bron: "ai" | "regels";
  model?: string;
  waarschuwing?: string | null;
}

export interface Zoekopdracht {
  id: number;
  titel: string;
  ervaring: string;
  landen: string[];
  talen: string[];
  tekst: string;
  eisen: string[];
  wensen: string[] | null;
  zoekplan: Zoekplan | null;
  instellingen: Instellingen;
  status: "wachtrij" | "bezig" | "klaar" | "fout" | "gestopt";
  fase: string;
  voortgang: Voortgang;
  fout: string | null;
  aangemaakt: number;
  gestart: number | null;
  afgerond: number | null;
  tellingen: Tellingen;
}

export interface KandidaatKort {
  id: number;
  naam: string;
  headline: string;
  stad: string;
  land: string;
  score: number | null;
  reden: string | null;
  status: Status;
  prive: number;
  bron_type: string;
  bron_url: string;
  beoordeeld_door: string | null;
  open_voor_werk: number;
  heeft_email?: number;
}

export interface EisResultaat {
  eis: string;
  soort?: "eis" | "wens";
  status: EisStatus;
  uitleg: string;
}

export interface Kandidaat extends KandidaatKort {
  zoekopdracht_id: number;
  over: string | null;
  ervaring: { titel: string; bedrijf: string; start_jaar: number | null; eind_jaar: number | null; omschrijving: string | null }[];
  opleiding: { instelling: string; graad: string; start_jaar: number | null; eind_jaar: number | null }[];
  vaardigheden: { naam: string; aanbevelingen: number }[];
  talen: { taal: string; niveau: string }[];
  email: string | null;
  opgehaald: number;
  eis_resultaten: EisResultaat[] | null;
  samenvatting: string | null;
  notitie: string;
  mail_taal: string;
  mail_toon: string;
  mail_onderwerp: string;
  mail_tekst: string;
  mail_gecontroleerd: number;
}

export interface LogRegel {
  id: number;
  ts: number;
  niveau: "info" | "ok" | "waarschuwing" | "fout";
  bericht: string;
  url: string | null;
  status: number | null;
  ms: number | null;
}

export interface ApiStatus {
  ai_beschikbaar: boolean;
  ai: { naam: string | null; label: string; model: string | null; model_slim: string | null; eu: boolean; melding: string | null };
  alleen_eu: boolean;
  bewaartermijn_dagen: number;
  organisatie: string;
  user_agent: string;
  inloggen: { aan: boolean; redirect_uri: string; methode: "geheim" | "certificaat" | null; melding: string };
}

export interface Gebruiker {
  verplicht: boolean;
  ingelogd: boolean;
  naam: string | null;
  email: string | null;
}

export interface VraagResultaat {
  antwoord: string;
  kandidaten: { id: number; relevantie: number; uitleg: string }[];
  doorzocht: number;
  model: string;
}

export class ApiFout extends Error {}

/** Naar het Microsoft-inlogscherm; daarna terug naar de huidige pagina. */
export function inlogUrl(): string {
  return `/api/auth/inloggen?terug=${encodeURIComponent(window.location.pathname + window.location.search)}`;
}

async function verzoek<T>(pad: string, init?: RequestInit): Promise<T> {
  let r: Response;
  try {
    const isForm = init?.body instanceof FormData;
    r = await fetch(pad, { ...init, headers: { ...(isForm ? {} : { "content-type": "application/json" }), ...(init?.headers ?? {}) }, cache: "no-store" });
  } catch {
    throw new ApiFout("De backend is niet bereikbaar. Draait 'python backend/run.py'?");
  }
  if (r.status === 401 && typeof window !== "undefined" && window.location.pathname !== "/inloggen") {
    window.location.assign(inlogUrl());
    throw new ApiFout("Je bent niet (meer) ingelogd. Je gaat naar het inlogscherm.");
  }
  if (!r.ok) {
    let bericht = `Fout ${r.status}`;
    try {
      const j = await r.json();
      bericht = typeof j.detail === "string" ? j.detail : bericht;
    } catch {}
    if (r.status === 500 || r.status === 502 || r.status === 504) bericht = "De backend is niet bereikbaar. Draait 'python backend/run.py'?";
    throw new ApiFout(bericht);
  }
  return r.json() as Promise<T>;
}

export const api = {
  ik: () => verzoek<Gebruiker>("/api/auth/ik"),
  uitloggen: () => verzoek<{ ok: boolean }>("/api/auth/uitloggen", { method: "POST" }),
  status: (ververs = false) => verzoek<ApiStatus>(`/api/status${ververs ? "?ververs=true" : ""}`),
  bronnen: () => verzoek<BronInfo[]>("/api/bronnen"),
  zoekopdrachten: () => verzoek<Zoekopdracht[]>("/api/zoekopdrachten"),
  zoekopdracht: (id: number | string) => verzoek<Zoekopdracht>(`/api/zoekopdrachten/${id}`),
  nieuw: (body: unknown) => verzoek<Zoekopdracht>("/api/zoekopdrachten", { method: "POST", body: JSON.stringify(body) }),
  opnieuw: (id: number | string) => verzoek(`/api/zoekopdrachten/${id}/opnieuw`, { method: "POST" }),
  stop: (id: number | string) => verzoek(`/api/zoekopdrachten/${id}/stop`, { method: "POST" }),
  verwijder: (id: number | string) => verzoek(`/api/zoekopdrachten/${id}`, { method: "DELETE" }),
  log: (id: number | string, na: number) => verzoek<LogRegel[]>(`/api/zoekopdrachten/${id}/log?na=${na}`),
  kandidaten: (id: number | string) => verzoek<KandidaatKort[]>(`/api/zoekopdrachten/${id}/kandidaten`),
  vraag: (id: number | string, vraag: string, top: number) =>
    verzoek<VraagResultaat>(`/api/zoekopdrachten/${id}/vraag`, { method: "POST", body: JSON.stringify({ vraag, top }) }),
  kandidaat: (id: number | string) => verzoek<Kandidaat>(`/api/kandidaten/${id}`),
  bijwerken: (id: number | string, body: Partial<Kandidaat>) =>
    verzoek<Kandidaat>(`/api/kandidaten/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  mail: (id: number | string, taal: string, toon: string) =>
    verzoek<Kandidaat & { mail_bron: string }>(`/api/kandidaten/${id}/mail`, { method: "POST", body: JSON.stringify({ taal, toon }) }),
  landen: () => verzoek<Land[]>("/api/landen"),
  analyse: (invoer: { bestand?: File; tekst?: string; url?: string }) => {
    const fd = new FormData();
    if (invoer.bestand) fd.append("bestand", invoer.bestand);
    if (invoer.tekst) fd.append("tekst", invoer.tekst);
    if (invoer.url) fd.append("url", invoer.url);
    return verzoek<Analyse>("/api/vacature/analyse", { method: "POST", body: fd });
  },
};

/** Elke bron in een (samengevoegde) kandidaat, met de bijbehorende profiel-URL. */
export function bronLinks(k: { bron_type: string; bron_url: string }): { label: string; url: string }[] {
  const labels = (k.bron_type ?? "").split(" + ");
  const urls = (k.bron_url ?? "").split(" ");
  return labels.map((label, i) => ({ label, url: urls[i] ?? urls[0] }));
}

export function initialen(naam: string | null | undefined): string {
  if (!naam) return "?";
  const delen = naam.replace(/\(.*\)/, "").trim().split(/\s+/);
  return ((delen[0]?.[0] ?? "") + (delen.length > 1 ? delen[delen.length - 1][0] : "")).toUpperCase();
}

export function tijd(ts: number | null | undefined): string {
  if (!ts) return "";
  return new Date(ts * 1000).toLocaleString("nl-NL", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export const STATUS_PILL: Record<Status, string> = {
  Nieuw: "pill",
  Goedgekeurd: "pill pill--ok",
  Twijfel: "pill pill--warn",
  Afgewezen: "pill pill--bad",
};
