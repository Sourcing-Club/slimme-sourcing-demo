"""Inloggen met Microsoft Entra ID (OpenID Connect, authorization code flow met PKCE via MSAL).

Staat alleen aan als ENTRA_TENANT_ID, ENTRA_CLIENT_ID en een geheim of certificaat zijn
ingesteld; anders werkt de tool zonder inloggen (alleen voor lokaal gebruik).

Hoe het werkt:
1. /api/auth/inloggen stuurt de browser naar het Microsoft-inlogscherm van de eigen organisatie.
2. Microsoft POST een eenmalige code naar /api/auth/callback (response_mode=form_post, dus
   niet in de URL). Die POST komt van een andere site, dus zonder onze cookies; we bewaren
   het antwoord en sturen de browser door naar /api/auth/afronden.
3. Daar komt de login-cookie wel mee. Die moet bij de state passen: zo hoort het antwoord
   bij deze browser. De backend wisselt de code zelf in (met het geheim of certificaat),
   controleert het ID-token en leest alleen naam, e-mailadres en de vaste gebruikers-ID (oid).
4. De tokens van Microsoft worden niet bewaard. De backend maakt een eigen sessie
   (willekeurige cookie, HttpOnly, SameSite=Lax) die na SESSIE_UREN verloopt.
"""
from __future__ import annotations

import hashlib
import re
import secrets
import threading
import time
from pathlib import Path
from urllib.parse import quote, urlsplit

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse

import config
from sourcing import db

SESSIE_COOKIE = "ss_sessie"
LOGIN_COOKIE = "ss_login"
LOGIN_GELDIG = 600  # seconden om het inloggen bij Microsoft af te ronden
SCOPES = ["email"]  # MSAL voegt zelf 'openid' en 'profile' toe; 'offline_access' sluiten we uit

AAN = bool(config.ENTRA_TENANT_ID and config.ENTRA_CLIENT_ID and (config.ENTRA_CLIENT_SECRET or config.ENTRA_CERTIFICAAT))
_HTTPS = config.ENTRA_REDIRECT_URI.startswith("https://")
_GUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def _origin(url: str) -> str:
    d = urlsplit(url)
    return f"{d.scheme}://{d.netloc}"


# Waar de frontend draait. Verzoeken die iets wijzigen, moeten van hier komen (tegen CSRF).
FRONTEND_ORIGINS = sorted({"http://localhost:3000", "http://127.0.0.1:3000", _origin(config.ENTRA_REDIRECT_URI)})
_EIGEN_ORIGINS = {f"http://{config.API_HOST}:{config.API_PORT}", f"http://localhost:{config.API_PORT}"}  # /docs

# Inlogpogingen die nog lopen: state -> {flow, terug, verloopt, antwoord}. Eén proces, dus geheugen is genoeg.
_wachtend: dict[str, dict] = {}
_lock = threading.Lock()


class InlogFout(Exception):
    pass


def status() -> dict:
    """Voor /api/status en de startmelding. Geeft nooit het geheim terug."""
    if not AAN:
        ontbreekt = [n for n, w in (("ENTRA_TENANT_ID", config.ENTRA_TENANT_ID), ("ENTRA_CLIENT_ID", config.ENTRA_CLIENT_ID),
                                    ("ENTRA_CLIENT_SECRET of ENTRA_CERTIFICAAT", config.ENTRA_CLIENT_SECRET or config.ENTRA_CERTIFICAAT)) if not w]
        return {"aan": False, "redirect_uri": config.ENTRA_REDIRECT_URI, "methode": None,
                "melding": "Inloggen staat uit. Ontbreekt in .env: " + ", ".join(ontbreekt)}
    return {"aan": True, "redirect_uri": config.ENTRA_REDIRECT_URI,
            "methode": "certificaat" if config.ENTRA_CERTIFICAAT else "geheim",
            "melding": f"Microsoft Entra ID, tenant {config.ENTRA_TENANT_ID}, sessie {config.SESSIE_UREN} uur"}


def origin_ok(pad: str, origin: str | None) -> bool:
    """Browsers sturen Origin mee bij POST/PATCH/DELETE. Andere websites weigeren we,
    behalve Microsoft bij de callback (die is beveiligd met state, PKCE en de login-cookie)."""
    return not origin or origin in FRONTEND_ORIGINS or origin in _EIGEN_ORIGINS or pad == "/api/auth/callback"


# --------------------------------------------------------------------------
# Sessies
# --------------------------------------------------------------------------
def _hash(token: str) -> str:
    # In de database staat alleen de hash: wie het bestand kan lezen, kan nog niet inloggen.
    return hashlib.sha256(token.encode()).hexdigest()


def gebruiker(request: Request) -> dict | None:
    token = request.cookies.get(SESSIE_COOKIE)
    if not token:
        return None
    return db.query_een("SELECT oid, naam, email, verloopt FROM sessies WHERE id=? AND verloopt > ?", (_hash(token), time.time()))


def _nieuwe_sessie(claims: dict) -> str:
    token = secrets.token_urlsafe(32)
    nu = time.time()
    db.uitvoeren("DELETE FROM sessies WHERE verloopt < ?", (nu,))
    db.invoegen("sessies", {
        "id": _hash(token), "oid": claims.get("oid"), "naam": claims.get("name") or "",
        "email": claims.get("email") or claims.get("preferred_username") or "",
        "aangemaakt": nu, "verloopt": nu + config.SESSIE_UREN * 3600,
    })
    return token


# --------------------------------------------------------------------------
# Microsoft
# --------------------------------------------------------------------------
def _credential() -> str | dict:
    if not config.ENTRA_CERTIFICAAT:
        return config.ENTRA_CLIENT_SECRET
    pad = Path(config.ENTRA_CERTIFICAAT)
    wachtwoord = config.ENTRA_CERTIFICAAT_WACHTWOORD or None
    if pad.suffix.lower() in (".pfx", ".p12"):
        return {"private_key_pfx_path": str(pad), "passphrase": wachtwoord}
    pem = pad.read_text(encoding="utf-8")  # .pem met private key én certificaat
    return {"private_key": pem, "public_certificate": pem, "passphrase": wachtwoord}


def _msal():
    import msal  # alleen nodig als inloggen aan staat

    # Per inlogpoging een nieuwe app met een lege token-cache: tokens van Microsoft bewaren we niet.
    return msal.ConfidentialClientApplication(
        config.ENTRA_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{config.ENTRA_TENANT_ID}",
        client_credential=_credential(),
        exclude_scopes=["offline_access"],
        token_cache=msal.TokenCache(),
    )


def _veilig_terug(pad: str) -> str:
    # Alleen een pad binnen de eigen site, zodat niemand de login als doorverwijzer kan misbruiken.
    return pad if pad.startswith("/") and not pad.startswith("//") and "\\" not in pad else "/"


def _begin(terug: str) -> tuple[str, str]:
    flow = _msal().initiate_auth_code_flow(SCOPES, redirect_uri=config.ENTRA_REDIRECT_URI, response_mode="form_post")
    nu = time.time()
    with _lock:
        for s in [s for s, w in _wachtend.items() if w["verloopt"] < nu]:
            del _wachtend[s]
        _wachtend[flow["state"]] = {"flow": flow, "terug": _veilig_terug(terug), "verloopt": nu + LOGIN_GELDIG, "antwoord": None}
    return flow["auth_uri"], flow["state"]


def _bewaar_antwoord(antwoord: dict) -> str:
    """Stap 2: het antwoord van Microsoft bewaren tot de browser zich bij /afronden meldt."""
    state = antwoord.get("state") or ""
    with _lock:
        w = _wachtend.get(state)
        if not w or w["verloopt"] < time.time() or w["antwoord"] is not None:
            raise InlogFout("De inlogpoging is onbekend of verlopen. Probeer het opnieuw.")
        w["antwoord"] = antwoord
    return state


def _afronden(state_cookie: str | None, state: str) -> tuple[dict, str]:
    """Stap 3: controleren dat het antwoord bij deze browser hoort en de code inwisselen."""
    if not state_cookie or not secrets.compare_digest(state_cookie, state):
        raise InlogFout("De inlogpoging hoort niet bij deze browser of is verlopen. Probeer het opnieuw.")
    with _lock:
        w = _wachtend.pop(state, None)
    if not w or w["verloopt"] < time.time() or not w["antwoord"]:
        raise InlogFout("De inlogpoging is verlopen. Probeer het opnieuw.")
    try:
        resultaat = _msal().acquire_token_by_auth_code_flow(w["flow"], w["antwoord"])
    except ValueError as e:  # MSAL: state of nonce klopt niet
        raise InlogFout(f"Het antwoord van Microsoft klopt niet ({e}).") from e
    if "error" in resultaat:
        raise InlogFout(resultaat.get("error_description") or resultaat["error"])
    claims = resultaat.get("id_token_claims") or {}
    if _GUID.fullmatch(config.ENTRA_TENANT_ID.lower()) and claims.get("tid") != config.ENTRA_TENANT_ID.lower():
        raise InlogFout("Dit account hoort niet bij de organisatie van deze tool.")
    if not claims.get("oid"):
        raise InlogFout("Microsoft gaf geen gebruikers-ID terug.")
    return claims, w["terug"]


# --------------------------------------------------------------------------
# Endpoints
# --------------------------------------------------------------------------
router = APIRouter(prefix="/api/auth")


def _naar_inlogpagina(**params: str) -> RedirectResponse:
    query = "&".join(f"{k}={quote(v)}" for k, v in params.items())
    resp = RedirectResponse(f"/inloggen?{query}" if query else "/inloggen", status_code=303)
    resp.delete_cookie(LOGIN_COOKIE, path="/api/auth")
    return resp


@router.get("/ik")
def ik(request: Request):
    g = gebruiker(request) if AAN else None
    return {"verplicht": AAN, "ingelogd": g is not None, "naam": g["naam"] if g else None, "email": g["email"] if g else None}


@router.get("/inloggen")
def inloggen(terug: str = "/"):
    if not AAN:
        return RedirectResponse(_veilig_terug(terug), status_code=303)
    try:
        url, state = _begin(terug)
    except Exception as e:  # noqa: BLE001  (Microsoft onbereikbaar, verkeerde tenant, ...)
        return _naar_inlogpagina(fout=f"Kon het inloggen niet starten: {e}")
    resp = RedirectResponse(url, status_code=303)
    resp.set_cookie(LOGIN_COOKIE, state, max_age=LOGIN_GELDIG, path="/api/auth", httponly=True, samesite="lax", secure=_HTTPS)
    return resp


@router.post("/callback")
async def callback(request: Request):
    # Komt van login.microsoftonline.com, dus zonder onze cookies (en niet via de Origin-check).
    if not AAN:
        return RedirectResponse("/", status_code=303)
    antwoord = {k: v for k, v in (await request.form()).items() if isinstance(v, str)}
    try:
        state = _bewaar_antwoord(antwoord)
    except InlogFout as e:
        return _naar_inlogpagina(fout=str(e))
    return RedirectResponse(f"/api/auth/afronden?state={quote(state)}", status_code=303)


@router.get("/afronden")
def afronden(request: Request, state: str = ""):
    try:
        claims, terug = _afronden(request.cookies.get(LOGIN_COOKIE), state)
    except InlogFout as e:
        return _naar_inlogpagina(fout=str(e)[:400])
    except Exception as e:  # noqa: BLE001  (Microsoft onbereikbaar, verkeerd geheim, ...)
        return _naar_inlogpagina(fout=f"Inloggen mislukt: {e}"[:400])
    resp = RedirectResponse(terug, status_code=303)
    resp.set_cookie(SESSIE_COOKIE, _nieuwe_sessie(claims), max_age=config.SESSIE_UREN * 3600, path="/",
                    httponly=True, samesite="lax", secure=_HTTPS)
    resp.delete_cookie(LOGIN_COOKIE, path="/api/auth")
    return resp


@router.post("/uitloggen")
def uitloggen(request: Request):
    # Alleen uit deze tool. Je Microsoft-account op de laptop blijft ingelogd.
    token = request.cookies.get(SESSIE_COOKIE)
    if token:
        db.uitvoeren("DELETE FROM sessies WHERE id=?", (_hash(token),))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(SESSIE_COOKIE, path="/")
    return resp
