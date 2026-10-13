"""API van de Slimme Sourcing-tool (gebruikt door de Next.js-frontend)."""
from __future__ import annotations

import re
import time
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, field_validator

import config
from sourcing import ai, bronnen, db, inloggen, landen, scraper, vacature, zoekplan
from sourcing.export import maak_docx
from sourcing.mail import maak_mail

db.init()
app = FastAPI(title="Slimme Sourcing API")
app.include_router(inloggen.router)


@app.middleware("http")
async def alleen_ingelogd(request: Request, call_next):
    """Weigert verzoeken van andere websites en, als Entra ID aan staat, iedereen die niet is ingelogd."""
    pad = request.url.path
    if request.method not in ("GET", "HEAD", "OPTIONS") and not inloggen.origin_ok(pad, request.headers.get("origin")):
        return JSONResponse({"detail": "Verzoek van een andere website geweigerd"}, status_code=403)
    if (inloggen.AAN and request.method != "OPTIONS" and pad.startswith("/api/") and not pad.startswith("/api/auth/")
            and not await run_in_threadpool(inloggen.gebruiker, request)):
        return JSONResponse({"detail": "Niet ingelogd"}, status_code=401)
    return await call_next(request)


# Na de middleware toegevoegd, zodat CORS de buitenste laag is.
app.add_middleware(CORSMiddleware, allow_origins=inloggen.FRONTEND_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


# --------------------------------------------------------------------------
# Modellen
# --------------------------------------------------------------------------
class Instellingen(BaseModel):
    max_per_bron: int = Field(100, ge=5, le=1000)
    gebruik_ai: bool = True
    bronnen: list[str] = Field(default_factory=lambda: [b.id for b in bronnen.alle().values() if b.info()["standaard_aan"]])

    @field_validator("bronnen")
    @classmethod
    def _bekende_bronnen(cls, v: list[str]) -> list[str]:
        onbekend = [b for b in v if b not in bronnen.alle()]
        if onbekend:
            raise ValueError(f"Onbekende bron(nen): {', '.join(onbekend)}")
        return v


class NieuweZoekopdracht(BaseModel):
    titel: str
    ervaring: Literal["start", "ervaren", "senior"] = "ervaren"
    landen: list[str] = []          # ISO-codes; leeg = heel Europa
    talen: list[str] = []
    tekst: str = ""
    eisen: list[str] = []
    wensen: list[str] = []
    zoekplan: dict | None = None
    instellingen: Instellingen = Instellingen()


class KandidaatUpdate(BaseModel):
    status: Literal["Nieuw", "Goedgekeurd", "Twijfel", "Afgewezen"] | None = None
    notitie: str | None = None
    mail_onderwerp: str | None = None
    mail_tekst: str | None = None
    mail_gecontroleerd: bool | None = None
    mail_taal: str | None = None
    mail_toon: str | None = None


class VraagVerzoek(BaseModel):
    vraag: str = Field(min_length=3, max_length=500)
    top: int = Field(100, ge=10, le=500)  # alleen de beste N kandidaten doorzoeken


class MailVerzoek(BaseModel):
    taal: Literal["nl", "en", "de", "fr"] = "en"
    toon: Literal["pers", "form"] = "pers"


# --------------------------------------------------------------------------
# Hulpfuncties
# --------------------------------------------------------------------------
def _zoek_of_404(zid: int) -> dict:
    z = db.query_een("SELECT * FROM zoekopdrachten WHERE id=?", (zid,))
    if not z:
        raise HTTPException(404, "Zoekopdracht niet gevonden")
    return z


def _kand_of_404(kid: int) -> dict:
    k = db.query_een("SELECT * FROM kandidaten WHERE id=?", (kid,))
    if not k:
        raise HTTPException(404, "Kandidaat niet gevonden")
    return k


def _tellingen(zid: int) -> dict:
    r = db.query_een(
        "SELECT COUNT(*) AS totaal, SUM(score >= 80) AS sterk, SUM(status='Nieuw') AS open, "
        "SUM(status='Goedgekeurd') AS goedgekeurd, SUM(status='Twijfel') AS twijfel, SUM(status='Afgewezen') AS afgewezen, "
        "SUM(score IS NOT NULL) AS geanalyseerd FROM kandidaten WHERE zoekopdracht_id=?", (zid,))
    return {k: (v or 0) for k, v in r.items()}


# --------------------------------------------------------------------------
# Endpoints
# --------------------------------------------------------------------------
@app.get("/api/status")
def status(ververs: bool = False):
    keuze = ai.kies_aanbieder(opnieuw=ververs)
    return {
        "ai_beschikbaar": keuze["naam"] is not None,
        "ai": keuze,
        "alleen_eu": config.ALLEEN_EU,
        "bewaartermijn_dagen": config.BEWAARTERMIJN_DAGEN,
        "organisatie": config.ORGANISATIE,
        "user_agent": config.USER_AGENT,
        "inloggen": inloggen.status(),
    }


@app.get("/api/bronnen")
def lijst_bronnen():
    return [bronnen.haal(i).info() for i in bronnen.gesorteerd(list(bronnen.alle()))]


@app.get("/api/landen")
def lijst_landen():
    return landen.lijst()


@app.post("/api/vacature/analyse")
async def vacature_analyse(bestand: UploadFile | None = File(None), tekst: str = Form(""), url: str = Form(""), titel: str = Form("")):
    """Vacature (bestand, geplakte tekst of link) -> tekst + zoekplan."""
    try:
        if bestand is not None and bestand.filename:
            inhoud = await bestand.read()
            if len(inhoud) > 15 * 1024 * 1024:
                raise ValueError("Bestand is groter dan 15 MB.")
            tekst = await run_in_threadpool(vacature.uit_bestand, bestand.filename, inhoud)
        elif url.strip() and not tekst.strip():
            tekst = await run_in_threadpool(vacature.uit_url, url.strip())
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"Kon de vacature niet lezen: {e}") from e
    tekst = (tekst or "").strip()
    if len(tekst) < 30:
        raise HTTPException(400, "Te weinig tekst gevonden. Plak de volledige vacaturetekst.")
    waarschuwing = None
    if ai.beschikbaar():
        try:
            plan = await run_in_threadpool(ai.zoekplan, tekst, titel)
            return {"tekst": tekst, "plan": plan, "bron": "ai", "model": ai.model(slim=True)}
        except Exception as e:  # noqa: BLE001
            waarschuwing = f"AI-analyse mislukt ({e}); eenvoudige analyse gebruikt."
    return {"tekst": tekst, "plan": zoekplan.regels(tekst, titel), "bron": "regels", "waarschuwing": waarschuwing}


@app.get("/api/zoekopdrachten")
def lijst_zoekopdrachten():
    db.opschonen()
    rijen = db.query("SELECT id, titel, landen, talen, status, fase, voortgang, instellingen, aangemaakt, gestart, afgerond FROM zoekopdrachten ORDER BY id DESC")
    for r in rijen:
        r["tellingen"] = _tellingen(r["id"])
    return rijen


@app.post("/api/zoekopdrachten")
def nieuwe_zoekopdracht(body: NieuweZoekopdracht):
    if not body.titel.strip():
        raise HTTPException(400, "Functietitel is verplicht")
    plan = zoekplan.normaliseer(body.zoekplan) if body.zoekplan else None
    zid = db.invoegen("zoekopdrachten", {
        "titel": body.titel.strip(), "vakgebied": "anders", "ervaring": body.ervaring,
        "landen": landen.normaliseer(body.landen), "talen": body.talen, "tekst": body.tekst,
        "eisen": [e for e in body.eisen if e.strip()], "wensen": [w for w in body.wensen if w.strip()],
        "zoekplan": plan, "instellingen": body.instellingen.model_dump(), "status": "wachtrij", "fase": "in de wachtrij",
        "voortgang": {}, "aangemaakt": time.time(),
    })
    scraper.start(zid)
    return _zoek_of_404(zid)


@app.get("/api/zoekopdrachten/{zid}")
def zoekopdracht(zid: int):
    z = _zoek_of_404(zid)
    z["tellingen"] = _tellingen(zid)
    return z


@app.post("/api/zoekopdrachten/{zid}/opnieuw")
def opnieuw(zid: int):
    z = _zoek_of_404(zid)
    if z["status"] == "bezig":
        raise HTTPException(409, "Deze zoekopdracht loopt nog")
    db.uitvoeren("DELETE FROM kandidaten WHERE zoekopdracht_id=? AND status='Nieuw'", (zid,))
    db.uitvoeren("DELETE FROM scrape_log WHERE zoekopdracht_id=?", (zid,))
    db.bijwerken("zoekopdrachten", zid, {"status": "wachtrij", "fase": "in de wachtrij", "voortgang": {}})
    scraper.start(zid)
    return {"ok": True}


@app.post("/api/zoekopdrachten/{zid}/stop")
def stop(zid: int):
    return {"gestopt": scraper.stop(zid)}


@app.delete("/api/zoekopdrachten/{zid}")
def verwijder(zid: int):
    scraper.stop(zid)
    db.uitvoeren("DELETE FROM kandidaten WHERE zoekopdracht_id=?", (zid,))
    db.uitvoeren("DELETE FROM scrape_log WHERE zoekopdracht_id=?", (zid,))
    db.uitvoeren("DELETE FROM zoekopdrachten WHERE id=?", (zid,))
    return {"ok": True}


@app.get("/api/zoekopdrachten/{zid}/log")
def scrape_log(zid: int, na: int = 0, limiet: int = 300):
    return db.query("SELECT * FROM scrape_log WHERE zoekopdracht_id=? AND id>? ORDER BY id ASC LIMIT ?", (zid, na, limiet))


@app.get("/api/zoekopdrachten/{zid}/kandidaten")
def kandidaten(zid: int):
    _zoek_of_404(zid)
    return db.query(
        "SELECT id, naam, headline, stad, land, score, reden, status, prive, bron_type, bron_url, beoordeeld_door, open_voor_werk, email IS NOT NULL AS heeft_email "
        "FROM kandidaten WHERE zoekopdracht_id=? ORDER BY score IS NULL, score DESC, id ASC", (zid,))


@app.post("/api/zoekopdrachten/{zid}/vraag")
def vraag(zid: int, body: VraagVerzoek):
    """Met AI zoeken in de gevonden kandidaten (de beste `top`, afgewezen kandidaten niet)."""
    z = _zoek_of_404(zid)
    if not ai.beschikbaar():
        raise HTTPException(400, "Er is geen AI-model ingesteld; zoeken met AI kan nu niet.")
    rijen = db.query("SELECT * FROM kandidaten WHERE zoekopdracht_id=? AND score IS NOT NULL AND status != 'Afgewezen' "
                     "ORDER BY score DESC, id ASC LIMIT ?", (zid, body.top))
    try:
        resultaat = ai.vraag(z, rijen, body.vraag.strip())
    except Exception as e:  # noqa: BLE001
        raise HTTPException(503, f"De AI gaf geen bruikbaar antwoord: {e}") from e
    return {**resultaat, "doorzocht": len(rijen), "model": ai.model(slim=True)}


@app.get("/api/kandidaten/{kid}")
def kandidaat(kid: int):
    return _kand_of_404(kid)


@app.patch("/api/kandidaten/{kid}")
def kandidaat_bijwerken(kid: int, body: KandidaatUpdate):
    _kand_of_404(kid)
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    data["bijgewerkt"] = time.time()
    db.bijwerken("kandidaten", kid, data)
    return _kand_of_404(kid)


@app.post("/api/kandidaten/{kid}/mail")
def mail_opnieuw(kid: int, body: MailVerzoek):
    k = _kand_of_404(kid)
    z = _zoek_of_404(k["zoekopdracht_id"])
    bron = "regels"
    onderwerp = tekst = None
    if ai.beschikbaar() and (z.get("instellingen") or {}).get("gebruik_ai", True):
        try:
            onderwerp, tekst = ai.mail(k, z, body.taal, body.toon)
            bron = "ai"
        except Exception:  # noqa: BLE001
            onderwerp = None
    if not onderwerp:
        onderwerp, tekst = maak_mail(k, z, body.taal, body.toon)
    db.bijwerken("kandidaten", kid, {"mail_onderwerp": onderwerp, "mail_tekst": tekst, "mail_taal": body.taal,
                                     "mail_toon": body.toon, "mail_gecontroleerd": 0, "bijgewerkt": time.time()})
    return {**_kand_of_404(kid), "mail_bron": bron}


@app.get("/api/zoekopdrachten/{zid}/export")
def export(zid: int, ids: str = "", secties: str = "samenvatting,match,mail,bronnen", privacy: Literal["volledig", "anoniem"] = "anoniem"):
    z = _zoek_of_404(zid)
    id_lijst = [int(x) for x in ids.split(",") if x.strip().isdigit()]
    if id_lijst:
        plek = ",".join("?" for _ in id_lijst)
        rijen = db.query(f"SELECT * FROM kandidaten WHERE zoekopdracht_id=? AND id IN ({plek}) ORDER BY score DESC", [zid, *id_lijst])
    else:
        rijen = db.query("SELECT * FROM kandidaten WHERE zoekopdracht_id=? AND status='Goedgekeurd' ORDER BY score DESC", (zid,))
    if not rijen:
        raise HTTPException(400, "Geen kandidaten om te exporteren")
    inhoud = maak_docx(z, rijen, set(secties.split(",")), privacy == "anoniem")
    slug = re.sub(r"[^a-z0-9]+", "-", z["titel"].lower()).strip("-")
    naam = f"sourcing_{slug}_{time.strftime('%Y-%m-%d')}.docx"
    return Response(inhoud, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="{naam}"'})
