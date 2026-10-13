"""De zoek-job: de gedeelde motor achter alle bronnen.

Stappen
1. Zoekplan: komt uit de vacature-analyse (of wordt hier alsnog gemaakt).
2. Alle gekozen bronnen zoeken tegelijk, elk in een eigen thread.
   Elke gevonden kandidaat wordt opgeslagen, samengevoegd met dezelfde persoon
   uit een andere bron, en meteen in de wachtrij voor beoordeling gezet.
3. Beoordelen (AI of regels) loopt parallel mee; aan het eind wachten we tot alles klaar is.

Wat voor elke bron hetzelfde is, staat hier:
- Veiligheid: een bron mag alleen zijn eigen API-hosts benaderen (Bron.api_hosts).
- Beleefd: eigen pauze per bron, wachten bij HTTP 429 of een op-limiet (Retry-After / X-RateLimit-Reset).
"""
from __future__ import annotations

import random
import threading
import time
import unicodedata
from concurrent.futures import Future, ThreadPoolExecutor, wait
from urllib.parse import urlparse

import httpx

import config
from sourcing import ai, bronnen, db, landen, scoring, zoekplan
from sourcing.bronnen import Bron, Gestopt, Overgeslagen
from sourcing.mail import maak_mail, standaard_taal

STOP_SIGNALEN: dict[int, threading.Event] = {}
LANGSTE_WACHTTIJD = 900  # seconden; langer wachten op een rate limit doen we niet


def _naam_sleutel(naam: str | None) -> str:
    n = unicodedata.normalize("NFKD", naam or "").encode("ascii", "ignore").decode().lower()
    return " ".join(w for w in "".join(c if c.isalnum() else " " for c in n).split() if len(w) > 1)


class ScrapeJob(threading.Thread):
    user_agent = config.USER_AGENT

    def __init__(self, zoek_id: int):
        super().__init__(daemon=True, name=f"zoek-{zoek_id}")
        self.zoek_id = zoek_id
        self.z = db.query_een("SELECT * FROM zoekopdrachten WHERE id=?", (zoek_id,))
        inst = self.z.get("instellingen") or {}
        self.max_per_bron = int(inst.get("max_per_bron") or inst.get("max_profielen") or 100)
        self.gebruik_ai = bool(inst.get("gebruik_ai", True)) and ai.beschikbaar()
        self.landen = landen.of_alle(self.z.get("landen"))
        gekozen = inst.get("bronnen") or [b.id for b in bronnen.alle().values() if b.info()["standaard_aan"]]
        self.bron_ids = bronnen.gesorteerd([b for b in gekozen if b in bronnen.alle()])
        self.stop = threading.Event()
        STOP_SIGNALEN[zoek_id] = self.stop
        self.teller = {"verzoeken": 0, "gevonden": 0, "geanalyseerd": 0, "fouten": 0, "rate_limits": 0, "bytes": 0,
                       "samengevoegd": 0, "bronnen": {b: {"status": "wachtrij", "kandidaten": 0, "melding": None} for b in self.bron_ids}}
        self._lock = threading.RLock()
        self._analyse: ThreadPoolExecutor | None = None
        self._taken: list[Future] = []
        self._laatst_bijgewerkt = 0.0

    # ---- hulpfuncties (ook gebruikt door de bronnen) -----------------------
    def log(self, niveau: str, bericht: str, **kw):
        db.log(self.zoek_id, niveau, bericht, **kw)

    def fase(self, fase: str):
        with self._lock:
            db.bijwerken("zoekopdrachten", self.zoek_id, {"fase": fase, "voortgang": self.teller})

    def voortgang(self, nu: bool = False):
        # Niet bij elk verzoek naar de database schrijven.
        if nu or time.time() - self._laatst_bijgewerkt > 0.7:
            self._laatst_bijgewerkt = time.time()
            with self._lock:
                db.bijwerken("zoekopdrachten", self.zoek_id, {"voortgang": self.teller})

    def check_stop(self):
        if self.stop.is_set():
            raise Gestopt()

    def _slaap(self, seconden: float):
        eind = time.time() + seconden
        while (rest := eind - time.time()) > 0:
            self.check_stop()
            time.sleep(min(0.2, rest))

    def bron_status(self, bron_id: str, status: str, melding: str | None = None):
        with self._lock:
            self.teller["bronnen"][bron_id].update({"status": status, "melding": melding})
        self.voortgang(nu=True)

    def verzoek(self, bron: Bron, methode: str, url: str, pogingen: int = 4, **kw) -> httpx.Response:
        host = urlparse(url).hostname
        if host not in bron.api_hosts:
            raise RuntimeError(f"Geblokkeerd: {host} hoort niet bij bron {bron.kort}.")
        poging = limieten = 0
        while poging < pogingen:
            poging += 1
            self.check_stop()
            if bron.vertraging > 0:
                self._slaap(bron.laatste + bron.vertraging * random.uniform(0.8, 1.2) - time.time())
            t0 = time.time()
            try:
                r = bron.client.request(methode, url, **kw)
            except httpx.HTTPError as e:
                with self._lock:
                    self.teller["fouten"] += 1
                self.log("fout", f"{bron.kort}: netwerkfout: {e}", url=url)
                self._slaap(2 * poging)
                continue
            finally:
                bron.laatste = time.time()
            ms = round((time.time() - t0) * 1000, 1)
            with self._lock:
                self.teller["verzoeken"] += 1
                self.teller["bytes"] += len(r.content)
            pad = urlparse(str(r.request.url)).path
            op = r.status_code == 429 or (r.status_code == 403 and r.headers.get("x-ratelimit-remaining") == "0")
            if op:
                with self._lock:
                    self.teller["rate_limits"] += 1
                limieten += 1
                poging -= 1
                if limieten > 10:
                    raise RuntimeError("Te vaak rate limit geraakt.")
                if r.headers.get("Retry-After", "").isdigit():
                    wacht = float(r.headers["Retry-After"])
                elif r.headers.get("x-ratelimit-reset", "").isdigit():
                    wacht = max(1.0, float(r.headers["x-ratelimit-reset"]) - time.time() + 1)
                else:
                    wacht = 10.0 * limieten
                if wacht > LANGSTE_WACHTTIJD:
                    raise RuntimeError(f"Limiet van {bron.kort} bereikt; pas over {wacht / 60:.0f} minuten weer mogelijk.")
                bron.vertraging = min(10.0, max(bron.vertraging * 1.5, 0.5))
                self.log("waarschuwing", f"{bron.kort}: limiet bereikt (HTTP {r.status_code}). Wacht {wacht:.0f} s.", url=pad, status=r.status_code, ms=ms)
                self.voortgang(nu=True)
                self._slaap(wacht)
                continue
            if r.status_code >= 500:
                with self._lock:
                    self.teller["fouten"] += 1
                self.log("fout", f"{bron.kort}: HTTP {r.status_code}", url=pad, status=r.status_code, ms=ms)
                self._slaap(2 * poging)
                continue
            if r.status_code >= 400:
                with self._lock:
                    self.teller["fouten"] += 1
            self.log("ok" if r.status_code < 400 else "fout", f"{bron.kort}: {methode} {pad}", url=str(r.request.url), status=r.status_code, ms=ms)
            return r
        raise RuntimeError(f"Na {pogingen} pogingen geen antwoord van {host}")

    # ---- stappen -----------------------------------------------------------
    def maak_plan(self) -> dict:
        plan = self.z.get("zoekplan")
        if plan:
            return plan
        self.fase("zoekplan maken")
        if self.gebruik_ai and self.z.get("tekst"):
            try:
                plan = ai.zoekplan(self.z["tekst"], self.z["titel"])
                self.log("info", f"Zoekplan door AI ({ai.model(slim=True)})")
            except Exception as e:  # noqa: BLE001
                self.log("waarschuwing", f"AI-zoekplan mislukt ({e}); terugval op regels")
        plan = plan or zoekplan.regels(self.z.get("tekst") or "", self.z["titel"])
        db.bijwerken("zoekopdrachten", self.zoek_id, {"zoekplan": plan})
        self.z["zoekplan"] = plan
        return plan

    def draai_bron(self, bron_id: str, plan: dict) -> str | None:
        bron = bronnen.haal(bron_id)(self)
        self.bron_status(bron_id, "bezig")
        try:
            for k in bron.zoek(plan):
                self.check_stop()
                self._bewaar_kandidaat(k, bron)
                self.voortgang()
            n = self.teller["bronnen"][bron_id]["kandidaten"]
            self.bron_status(bron_id, "klaar")
            self.log("ok", f"{bron.kort}: klaar, {n} kandidaten")
        except Gestopt:
            self.bron_status(bron_id, "gestopt")
        except Overgeslagen as e:
            self.bron_status(bron_id, "overgeslagen", str(e))
            self.log("info", f"{bron.kort} overgeslagen: {e}")
        except Exception as e:  # noqa: BLE001
            self.bron_status(bron_id, "fout", str(e))
            self.log("fout", f"{bron.kort} mislukt: {e}")
            return f"{bron.kort}: {e}"
        finally:
            bron.sluit()
        return None

    def _bewaar_kandidaat(self, k: dict, bron: Bron) -> None:
        """Slaat een kandidaat op. Zelfde persoon (naam + land) al gevonden via een andere bron? Dan samenvoegen."""
        k = {**k, "bron_type": k.get("bron_type") or bron.label}
        k.update({"zoekopdracht_id": self.zoek_id, "opgehaald": time.time(), "bijgewerkt": time.time()})
        with self._lock:
            bestaand = db.query_een("SELECT id FROM kandidaten WHERE zoekopdracht_id=? AND slug=?", (self.zoek_id, k["slug"]))
            if bestaand:
                return
            sleutel = _naam_sleutel(k.get("naam"))
            if sleutel and " " in sleutel:
                for d in db.query("SELECT * FROM kandidaten WHERE zoekopdracht_id=? AND (land=? OR land IS NULL OR ? IS NULL)",
                                  (self.zoek_id, k.get("land"), k.get("land"))):
                    if _naam_sleutel(d["naam"]) != sleutel or k["bron_type"] in (d["bron_type"] or "").split(" + "):
                        continue
                    extra = {"bron_type": f"{d['bron_type']} + {k['bron_type']}", "bron_url": f"{d['bron_url']} {k['bron_url']}"}
                    for veld in ("headline", "stad", "land", "over", "email"):
                        if not d.get(veld) and k.get(veld):
                            extra[veld] = k[veld]
                    for veld in ("ervaring", "opleiding", "vaardigheden", "talen"):
                        if k.get(veld):
                            extra[veld] = (d.get(veld) or []) + [x for x in k[veld] if x not in (d.get(veld) or [])]
                    if k.get("open_voor_werk"):
                        extra["open_voor_werk"] = 1
                    db.bijwerken("kandidaten", d["id"], extra)
                    self.teller["samengevoegd"] += 1
                    self.log("info", f"Zelfde persoon in meerdere bronnen, samengevoegd: {d['naam']}")
                    if d["status"] == "Nieuw":
                        self._beoordeel_later(d["id"])  # opnieuw, met de extra gegevens
                    return
            kid = db.invoegen("kandidaten", k)
            self.teller["bronnen"][bron.id]["kandidaten"] += 1
            self.teller["gevonden"] += 1
        self._beoordeel_later(kid)

    def _beoordeel_later(self, kid: int) -> None:
        if self._analyse:
            self._taken.append(self._analyse.submit(self._beoordeel, kid))

    def _beoordeel(self, kid: int, slim: bool = False) -> None:
        if self.stop.is_set():
            return
        k = db.query_een("SELECT * FROM kandidaten WHERE id=?", (kid,))
        if not k:
            return
        taal = standaard_taal(k)
        resultaat = None
        if self.gebruik_ai:
            try:
                resultaat = ai.beoordeel(k, self.z, taal, "pers", slim=slim)
            except Exception as e:  # noqa: BLE001
                if slim:
                    self.log("waarschuwing", f"Tweede beoordeling mislukt voor {k.get('naam')} ({e}); eerste score blijft staan")
                    return
                self.log("waarschuwing", f"AI-beoordeling mislukt voor {k.get('naam')} ({e}); terugval op regels")
        if not resultaat:
            resultaat = scoring.beoordeel(k, self.z)
        # Eerst een gratis sjabloonmail; een persoonlijke AI-mail maak je pas bij het beoordelen (scheelt tokens).
        onderwerp, tekst = maak_mail({**k, **resultaat}, self.z, taal, "pers")
        resultaat["mail_onderwerp"], resultaat["mail_tekst"] = onderwerp, tekst
        resultaat.update({"mail_taal": taal, "mail_toon": "pers", "bijgewerkt": time.time()})
        db.bijwerken("kandidaten", kid, resultaat)
        with self._lock:
            self.teller["herbeoordeeld" if slim else "geanalyseerd"] += 1
        self.voortgang()

    def _wacht_op_beoordelingen(self) -> None:
        while True:
            open_ = [t for t in self._taken if not t.done()]
            if not open_:
                break
            wait(open_, timeout=1)
            self.check_stop()
            self.voortgang()

    def _herbeoordeel_top(self) -> None:
        """Tweede ronde: de beste kandidaten nog eens door het slimme model, met de hele vacaturetekst.
        Dat model is strenger en preciezer; zo kost het alleen geld voor kandidaten die ertoe doen."""
        n = config.AI_TOPLIJST
        if not (self.gebruik_ai and n > 0 and ai.model(slim=True) != ai.model()):
            return
        self.teller["herbeoordeeld"] = 0
        gedaan: set[int] = set()
        # In rondes: het slimme model scoort anders dan het snelle, dus na een ronde kunnen er nog niet gecontroleerde
        # kandidaten in de top staan. Doorgaan tot de hele top gecontroleerd is, met een plafond voor de kosten.
        while len(gedaan) < 2 * n:
            top = db.query("SELECT id FROM kandidaten WHERE zoekopdracht_id=? AND status='Nieuw' AND beoordeeld_door='ai' "
                           "AND score >= 50 ORDER BY score DESC LIMIT ?", (self.zoek_id, n))
            nieuw = [r["id"] for r in top if r["id"] not in gedaan][:2 * n - len(gedaan)]
            if not nieuw:
                break
            gedaan.update(nieuw)
            self.fase(f"top {n} controleren met {ai.model(slim=True)} ({len(gedaan)} kandidaten)")
            self.log("info", f"{len(nieuw)} topkandidaten opnieuw beoordelen met {ai.model(slim=True)}")
            self._taken += [self._analyse.submit(self._beoordeel, kid, True) for kid in nieuw]
            self._wacht_op_beoordelingen()

    # ---- hoofdlus ----------------------------------------------------------
    def run(self):
        db.bijwerken("zoekopdrachten", self.zoek_id, {"status": "bezig", "gestart": time.time(), "fout": None, "afgerond": None})
        regio = "heel Europa" if not self.z.get("landen") else ", ".join(landen.naam(c) or c for c in self.landen)
        self.log("info", f"Start '{self.z['titel']}' · {regio} · bronnen: {', '.join(self.bron_ids)} · "
                         f"max {self.max_per_bron} per bron · {'AI: ' + str(ai.model()) if self.gebruik_ai else 'regels (geen AI)'}")
        try:
            if not self.bron_ids:
                raise RuntimeError("Geen bronnen gekozen.")
            plan = self.maak_plan()
            self.fase(f"zoeken in {len(self.bron_ids)} bronnen")
            with ThreadPoolExecutor(max_workers=config.AI_PARALLEL if self.gebruik_ai else 2) as analyse:
                self._analyse = analyse
                with ThreadPoolExecutor(max_workers=len(self.bron_ids)) as zoekers:
                    fouten = [f for f in zoekers.map(lambda b: self.draai_bron(b, plan), self.bron_ids) if f]
                self.check_stop()
                self.fase("laatste kandidaten beoordelen" + (" (AI)" if self.gebruik_ai else ""))
                self._wacht_op_beoordelingen()
                self._herbeoordeel_top()
            self._analyse = None
            statussen = [b["status"] for b in self.teller["bronnen"].values()]
            if fouten and all(s in ("fout", "overgeslagen") for s in statussen) and "fout" in statussen:
                raise RuntimeError("Geen enkele bron gaf resultaten. " + " · ".join(fouten))
            db.bijwerken("zoekopdrachten", self.zoek_id, {"status": "klaar", "fase": "klaar", "afgerond": time.time(), "voortgang": self.teller})
            duur = time.time() - (db.query_een("SELECT gestart FROM zoekopdrachten WHERE id=?", (self.zoek_id,))["gestart"] or time.time())
            self.log("ok", f"Klaar in {duur / 60:.1f} min · {self.teller['gevonden']} kandidaten · {self.teller['verzoeken']} verzoeken")
        except Gestopt:
            db.bijwerken("zoekopdrachten", self.zoek_id, {"status": "gestopt", "fase": "gestopt door gebruiker", "afgerond": time.time(), "voortgang": self.teller})
            self.log("waarschuwing", "Gestopt door gebruiker")
        except Exception as e:  # noqa: BLE001
            db.bijwerken("zoekopdrachten", self.zoek_id, {"status": "fout", "fase": "fout", "fout": str(e), "afgerond": time.time(), "voortgang": self.teller})
            self.log("fout", f"Fout: {e}")
        finally:
            STOP_SIGNALEN.pop(self.zoek_id, None)


def start(zoek_id: int) -> None:
    ScrapeJob(zoek_id).start()


def stop(zoek_id: int) -> bool:
    ev = STOP_SIGNALEN.get(zoek_id)
    if ev:
        ev.set()
        return True
    return False
