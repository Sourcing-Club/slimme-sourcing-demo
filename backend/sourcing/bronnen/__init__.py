"""Alle bronnen. Importeer hier elke bron zodat @registreer hem aanmeldt."""
from sourcing.bronnen.basis import Bron, Gestopt, Overgeslagen, alle, haal, registreer  # noqa: F401
from sourcing.bronnen import github, openalex, orcid, web  # noqa: F401,E402

# Volgorde in lijsten en filters.
VOLGORDE = ["linkedin", "openalex", "orcid", "github"]


def gesorteerd(ids: list[str]) -> list[str]:
    return sorted(ids, key=lambda i: VOLGORDE.index(i) if i in VOLGORDE else len(VOLGORDE))


def gevonden_via(bron_type: str | None) -> str:
    """Waar een kandidaat gevonden is, voor de mail (AVG art. 14)."""
    labels = [d.strip() for d in (bron_type or "").split(" + ") if d.strip()]
    delen = [b.gevonden_via for b in alle().values() if b.label in labels]
    return " en ".join(dict.fromkeys(delen)) or "een openbaar profiel"
