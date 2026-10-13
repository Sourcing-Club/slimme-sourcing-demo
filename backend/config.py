"""Centrale instellingen. Waarden komen uit omgevingsvariabelen of uit ../.env."""
from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


def _load_env_file() -> None:
    """Heel kleine .env-lezer, zodat python-dotenv niet nodig is."""
    for path in (ROOT_DIR / ".env", BACKEND_DIR / ".env"):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


_load_env_file()


def _ja(waarde: str) -> bool:
    return waarde.strip().lower() not in ("0", "false", "nee", "no", "")


# --- Sourcing-API ------------------------------------------------------------
API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8000"))
SOURCING_DB = DATA_DIR / "sourcing.db"
USER_AGENT = "SlimmeSourcing/1.0 (+recruitment-onderzoek)"

# --- Inloggen met Microsoft Entra ID ------------------------------------------
# Leeg = inloggen uit (alleen voor lokaal gebruik). Wat je van IT nodig hebt: zie ENTRA-ID.md.
ENTRA_TENANT_ID = os.getenv("ENTRA_TENANT_ID", "").strip()        # Directory (tenant) ID
ENTRA_CLIENT_ID = os.getenv("ENTRA_CLIENT_ID", "").strip()        # Application (client) ID
ENTRA_CLIENT_SECRET = os.getenv("ENTRA_CLIENT_SECRET", "").strip()
# In plaats van een geheim: een certificaat (.pfx, of .pem met private key en certificaat).
ENTRA_CERTIFICAAT = os.getenv("ENTRA_CERTIFICAAT", "").strip()
ENTRA_CERTIFICAAT_WACHTWOORD = os.getenv("ENTRA_CERTIFICAAT_WACHTWOORD", "").strip()
# Moet precies zo in de app-registratie staan (platform 'Web').
ENTRA_REDIRECT_URI = os.getenv("ENTRA_REDIRECT_URI", "http://localhost:3000/api/auth/callback").strip()
SESSIE_UREN = int(os.getenv("SESSIE_UREN", "8"))

# Naam van de organisatie in mails en exports.
ORGANISATIE = os.getenv("ORGANISATIE", "NVWA").strip() or "NVWA"
ORGANISATIE_VOLUIT = os.getenv("ORGANISATIE_VOLUIT", "Nederlandse Voedsel- en Warenautoriteit").strip()

# --- Bronnen -------------------------------------------------------------------
# OpenAlex + ORCID: werken zonder sleutel. Een gratis OpenAlex-sleutel voorkomt
# afremmen bij drukte (https://openalex.org/rest-api).
OPENALEX_API_KEY = os.getenv("OPENALEX_API_KEY", "").strip()
OPENALEX_MAILTO = os.getenv("OPENALEX_MAILTO", "").strip()

# GitHub: werkt zonder token, maar dan maar 60 profielen per uur.
# Een token (github.com/settings/tokens, geen rechten nodig) geeft 5000 per uur.
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

# Openbare profielen (LinkedIn) via een zoekmachine-API ("X-ray search").
# We bezoeken LinkedIn zelf niet: we lezen alleen de zoekresultaten.
# Eén sleutel is genoeg. WEB_ZOEK_AANBIEDER: auto | serper | brave | linkup
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "").strip()    # serper.dev (Google-resultaten)
BRAVE_API_KEY = os.getenv("BRAVE_API_KEY", "").strip()      # brave.com/search/api
LINKUP_API_KEY = os.getenv("LINKUP_API_KEY", "").strip()    # linkup.so (Frans, EU)
WEB_ZOEK_AANBIEDER = os.getenv("WEB_ZOEK_AANBIEDER", "auto").strip().lower()

# Persoonsgegevens worden na deze termijn automatisch verwijderd (AVG).
BEWAARTERMIJN_DAGEN = int(os.getenv("BEWAARTERMIJN_DAGEN", "30"))

# --- AI-taalmodel --------------------------------------------------------------
# Per aanbieder twee modellen:
#  - model:      per kandidaat (beoordelen, mail). Snel en goedkoop.
#  - model_slim: één keer per zoekopdracht (vacature analyseren, zoekplan). Zo slim mogelijk.
# ALLEEN_EU=true blokkeert aanbieders buiten de EU (OpenAI, gewone OpenRouter).
ALLEEN_EU = _ja(os.getenv("ALLEEN_EU", "true"))

_or_eu = _ja(os.getenv("OPENROUTER_EU", "false"))
_or_model = os.getenv("OPENROUTER_MODEL", "mistralai/mistral-small-3.2-24b-instruct")
AANBIEDERS = {
    "mistral": {
        "label": "Mistral AI (Frankrijk, EU-hosting)",
        "base_url": "https://api.mistral.ai/v1",
        "sleutel": os.getenv("MISTRAL_API_KEY", "").strip(),
        "model": os.getenv("MISTRAL_MODEL", "mistral-medium-latest"),
        "model_slim": os.getenv("MISTRAL_MODEL_SLIM", "mistral-large-latest"),
        "eu": True,
    },
    "ollama": {
        "label": "Lokaal model via Ollama (data blijft op deze computer)",
        "base_url": os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/v1",
        "sleutel": "ollama",
        "model": os.getenv("OLLAMA_MODEL", "mistral-nemo"),
        "model_slim": os.getenv("OLLAMA_MODEL_SLIM", os.getenv("OLLAMA_MODEL", "mistral-nemo")),
        "eu": True,
    },
    # OpenRouter: OPENROUTER_EU=true -> eu.openrouter.ai (Business-abonnement), telt als EU.
    # Anders via de VS. OPENROUTER_PRIVACY=false zet zero data retention uit (nodig voor :free-modellen).
    "openrouter": {
        "label": ("OpenRouter (EU in-region)" if _or_eu
                  else f"OpenRouter (via VS, naar {os.getenv('OPENROUTER_AANBIEDERS', 'mistral') or 'elke aanbieder'})")
                 + ("" if _ja(os.getenv("OPENROUTER_PRIVACY", "true")) else ", ZONDER privacyregels"),
        "base_url": os.getenv("OPENROUTER_BASE_URL") or (
            "https://eu.openrouter.ai/api/v1" if _or_eu else "https://openrouter.ai/api/v1"),
        "sleutel": os.getenv("OPENROUTER_API_KEY", "").strip(),
        "model": _or_model,
        "model_slim": os.getenv("OPENROUTER_MODEL_SLIM", _or_model),
        "eu": _or_eu,
        "aanbieders": [a.strip() for a in os.getenv("OPENROUTER_AANBIEDERS", "mistral").split(",") if a.strip()],
        "privacy": _ja(os.getenv("OPENROUTER_PRIVACY", "true")),
    },
    "openai": {
        "label": "OpenAI (Verenigde Staten)",
        "base_url": None,
        "sleutel": os.getenv("OPENAI_API_KEY", "").strip(),
        "model": os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
        "model_slim": os.getenv("OPENAI_MODEL_SLIM", "gpt-5.5"),
        "eu": False,
    },
}
# 'auto' kiest: Mistral > OpenRouter > Ollama (als die draait) > OpenAI > geen, binnen de ALLEEN_EU-regel.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").lower()
# Hoeveel kandidaten tegelijk door het model beoordeeld worden.
AI_PARALLEL = int(os.getenv("AI_PARALLEL", "6"))
# Hoe lang redeneermodellen (gpt-5*, o*) nadenken: none | low | medium | high. Minder = goedkoper.
AI_DENKWERK = os.getenv("AI_DENKWERK", "none")
AI_DENKWERK_SLIM = os.getenv("AI_DENKWERK_SLIM", "low")
# Tweede ronde: de beste N kandidaten (score 50+) nog eens laten beoordelen door het slimme model. 0 = uit.
AI_TOPLIJST = int(os.getenv("AI_TOPLIJST", "100"))
