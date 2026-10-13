"""Sjablonen voor de concept-benaderingsmail (terugval als er geen AI is)."""
from __future__ import annotations

import config
from sourcing import bronnen
from sourcing.scoring import HUIDIG_JAAR, jaren_ervaring

# Hoe de bron in elke taal heet (AVG art. 14: vertel waar je de gegevens vond).
VIA = {
    "nl": {"OpenAlex": "uw publicaties in de openbare database OpenAlex", "ORCID": "uw openbare ORCID-profiel",
           "GitHub": "uw openbare GitHub-profiel", "LinkedIn": "uw openbare LinkedIn-profiel"},
    "en": {"OpenAlex": "your publications in the open database OpenAlex", "ORCID": "your public ORCID profile",
           "GitHub": "your public GitHub profile", "LinkedIn": "your public LinkedIn profile"},
    "de": {"OpenAlex": "Ihre Veröffentlichungen in der offenen Datenbank OpenAlex", "ORCID": "Ihr öffentliches ORCID-Profil",
           "GitHub": "Ihr öffentliches GitHub-Profil", "LinkedIn": "Ihr öffentliches LinkedIn-Profil"},
}
STANDAARD_VIA = {"nl": "een openbaar professioneel profiel", "en": "your public professional profile", "de": "ein öffentliches Berufsprofil"}


def _voornaam(k: dict) -> str:
    naam = (k.get("naam") or "").strip()
    return naam.split(" ")[0] if naam and not k.get("prive") else "[naam]"


def _sterkste_punt(k: dict, taal: str) -> str:
    huidige = (k.get("ervaring") or [{}])[0]
    jaren = jaren_ervaring(k.get("ervaring"))
    titel = huidige.get("titel") or k.get("headline") or ""
    if taal == "nl":
        return f"uw {jaren} jaar ervaring, onder meer als {titel}"
    if taal == "de":
        return f"Ihre {jaren} Jahre Berufserfahrung, u. a. als {titel}"
    return f"your {jaren} years of experience, including your work as {titel}"


def _via(k: dict, taal: str) -> str:
    labels = (k.get("bron_type") or "").split(" + ")
    for b in bronnen.alle().values():
        if b.label in labels and b.kort in VIA.get(taal, {}):
            return VIA[taal][b.kort]
    return STANDAARD_VIA.get(taal, STANDAARD_VIA["en"])


def maak_mail(k: dict, z: dict, taal: str = "en", toon: str = "pers") -> tuple[str, str]:
    naam = _voornaam(k)
    functie = z.get("titel") or "[functie]"
    punt = _sterkste_punt(k, taal)
    if taal == "nl":
        onderwerp = f"Uw ervaring en een functie als {functie.lower()} bij {config.ORGANISATIE}"
        aanhef = f"Beste {naam}," if toon == "pers" else f"Geachte heer/mevrouw {(k.get('naam') or '[naam]').split(' ')[-1]},"
        tekst = (
            f"{aanhef}\n\n"
            + f"Via {_via(k, 'nl')} kwam ik uw naam tegen. Vooral {punt} viel mij op.\n\n"
            f"{config.ORGANISATIE_VOLUIT} ({config.ORGANISATIE}) zoekt een {functie.lower()} in [regio]. "
            f"Wij bieden [aanbod: salaris, verhuishulp, taalcursus].\n\n"
            + ("Heeft u zin in een kort, vrijblijvend gesprek?\n\n" if toon == "pers" else "Ik zou graag vrijblijvend kennismaken. Laat u mij weten of u daarvoor openstaat?\n\n")
            + "Met vriendelijke groet,\n[Naam recruiter]\n" + config.ORGANISATIE
        )
    elif taal == "de":
        onderwerp = f"Ihre Erfahrung und eine Stelle als {functie} bei {config.ORGANISATIE}"
        aanhef = f"Hallo {naam}," if toon == "pers" else f"Sehr geehrte/r {(k.get('naam') or '[Name]').split(' ')[-1]},"
        tekst = (
            f"{aanhef}\n\n"
            + f"Über {_via(k, 'de')} bin ich auf Sie aufmerksam geworden. Besonders {punt} hat mich angesprochen.\n\n"
            f"Die niederländische Organisation {config.ORGANISATIE_VOLUIT} ({config.ORGANISATIE}) sucht eine/n {functie} in [Region]. "
            f"Wir bieten [Angebot: Gehalt, Umzugshilfe, Sprachkurs].\n\n"
            "Hätten Sie Interesse an einem kurzen, unverbindlichen Gespräch?\n\n"
            + "Mit freundlichen Grüßen\n[Naam recruiter]\n" + config.ORGANISATIE
        )
    else:
        onderwerp = f"Your experience and a {functie.lower()} role at {config.ORGANISATIE}"
        aanhef = f"Dear {naam}," if toon == "pers" else f"Dear Dr {(k.get('naam') or '[name]').split(' ')[-1]},"
        tekst = (
            f"{aanhef}\n\n"
            + f"I came across {_via(k, 'en')}, and {punt} stood out to me.\n\n"
            f"{config.ORGANISATIE_VOLUIT} ({config.ORGANISATIE}) in the Netherlands is looking for a {functie.lower()} in [regio]. "
            f"We offer [aanbod: salary, relocation support, Dutch language course].\n\n"
            + ("Would you be open to a short call, without any obligation?\n\n" if toon == "pers" else "I would welcome the opportunity to tell you more. Please let me know if you are interested.\n\n")
            + "Kind regards,\n[Naam recruiter]\n" + config.ORGANISATIE
        )
    return onderwerp, tekst


def standaard_taal(k: dict) -> str:
    talen = {t.get("taal"): t.get("niveau") for t in k.get("talen") or []}
    if k.get("land") in ("Nederland", "België") or talen.get("Nederlands") in ("C1", "C2", "Moedertaal"):
        return "nl"
    if k.get("land") in ("Duitsland", "Oostenrijk", "Zwitserland", "Liechtenstein") and "Engels" not in talen:
        return "de"
    return "en"


__all__ = ["maak_mail", "standaard_taal", "HUIDIG_JAAR"]
