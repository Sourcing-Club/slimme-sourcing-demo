"""Bron: GitHub-gebruikers (officiële REST API). Alleen zinvol voor technische functies.

Het zoekplan bevat GitHub-zoekvragen (bv. '"data engineer" in:bio language:python').
We zoeken per land (location:<land>), grootste landen eerst, en halen daarna
het openbare profiel op. 'hireable' wordt 'open voor werk'.

Zonder GITHUB_TOKEN: 10 zoekopdrachten per minuut en 60 profielen per uur.
Met een token (geen rechten nodig): 30 per minuut en 5000 per uur.
"""
from __future__ import annotations

from typing import Iterator

import config
from sourcing import landen
from sourcing.bronnen.basis import Bron, Overgeslagen, registreer

API = "https://api.github.com"
ZONDER_TOKEN_MAX = 50


@registreer
class GitHubBron(Bron):
    id = "github"
    label = "GitHub (open API)"
    kort = "GitHub"
    uitleg = "ontwikkelaars en dataspecialisten; alleen gebruikt bij technische vacatures"
    website = "https://github.com"
    api_hosts = {"api.github.com"}
    standaard_aan = False
    gevonden_via = "uw openbare GitHub-profiel"
    min_vertraging = 2.1 if config.GITHUB_TOKEN else 6.2  # zoek-limiet: 30 of 10 per minuut

    @classmethod
    def status(cls):
        if config.GITHUB_TOKEN:
            return True, None
        return True, f"Zonder GITHUB_TOKEN maximaal {ZONDER_TOKEN_MAX} profielen per uur."

    def __init__(self, job):
        super().__init__(job)
        self.client.headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
        if config.GITHUB_TOKEN:
            self.client.headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"

    def zoek(self, plan: dict) -> Iterator[dict]:
        vragen = [v for v in plan.get("github") or [] if v.strip()]
        if not vragen:
            raise Overgeslagen("geen technische vacature")
        maximum = self.job.max_per_bron if config.GITHUB_TOKEN else min(self.job.max_per_bron, ZONDER_TOKEN_MAX)
        gezien: set[str] = set()
        for land in self.job.landen:
            for vraag in vragen:
                pagina = 1
                while len(gezien) < maximum and pagina <= 5:
                    self.job.check_stop()
                    plaats = landen.engels(land)
                    r = self.get(f"{API}/search/users", params={
                        "q": f'{vraag} location:"{plaats}"', "per_page": 50, "page": pagina})
                    if r.status_code == 422:
                        self.log("waarschuwing", f"ongeldige zoekvraag overgeslagen: {vraag}")
                        break
                    if r.status_code != 200:
                        raise RuntimeError(f"GitHub gaf HTTP {r.status_code}: {r.text[:200]}")
                    items = r.json().get("items", [])
                    self.log("info", f"{vraag} in {plaats}, pagina {pagina}: {len(items)} gebruikers (totaal {r.json().get('total_count')})")
                    for item in items:
                        login = item["login"]
                        if login in gezien or item.get("type") != "User":
                            continue
                        gezien.add(login)
                        k = self._profiel(login, land)
                        if k:
                            yield k
                        if len(gezien) >= maximum:
                            return
                    if len(items) < 50:
                        break
                    pagina += 1
                if len(gezien) >= maximum:
                    return

    def _profiel(self, login: str, land: str) -> dict | None:
        # Profielen mogen sneller dan zoekopdrachten.
        oud, self.vertraging = self.vertraging, 0.1
        try:
            r = self.get(f"{API}/users/{login}")
            if r.status_code != 200:
                return None
            u = r.json()
            talen: dict[str, int] = {}
            onderwerpen: list[str] = []
            if config.GITHUB_TOKEN:
                rr = self.get(f"{API}/users/{login}/repos", params={"sort": "pushed", "per_page": 30})
                if rr.status_code == 200:
                    for repo in rr.json():
                        if repo.get("fork"):
                            continue
                        if repo.get("language"):
                            talen[repo["language"]] = talen.get(repo["language"], 0) + 1
                        onderwerpen += repo.get("topics") or []
        finally:
            self.vertraging = oud
        bio = (u.get("bio") or "").strip()
        bedrijf = (u.get("company") or "").strip().lstrip("@")
        headline = bio.split("\n")[0][:140] if bio else (f"Ontwikkelaar bij {bedrijf}" if bedrijf else "GitHub-ontwikkelaar")
        over = " ".join(x for x in (
            bio,
            f"Werkt bij {bedrijf}." if bedrijf else "",
            f"{u.get('public_repos', 0)} openbare repositories, {u.get('followers', 0)} volgers.",
            f"Website: {u['blog']}." if u.get("blog") else "",
            f"Actief op GitHub sinds {u.get('created_at', '')[:4]}." if u.get("created_at") else "",
        ) if x)
        vaardigheden = [{"naam": t, "aanbevelingen": n} for t, n in sorted(talen.items(), key=lambda x: -x[1])[:8]]
        vaardigheden += [{"naam": t, "aanbevelingen": 0} for t in list(dict.fromkeys(onderwerpen))[:8]]
        return {
            "slug": f"github-{login.lower()}",
            "bron_url": u.get("html_url") or f"https://github.com/{login}",
            "naam": (u.get("name") or "").strip() or login,
            "headline": headline,
            "stad": u.get("location"),
            "land": landen.naam(land),
            "over": over,
            "ervaring": [{"titel": "Ontwikkelaar", "bedrijf": bedrijf, "start_jaar": None, "eind_jaar": None, "omschrijving": None}] if bedrijf else [],
            "opleiding": [],
            "vaardigheden": vaardigheden,
            "talen": [],
            "open_voor_werk": 1 if u.get("hireable") else 0,
            # Alleen een e-mailadres dat de persoon zelf openbaar op het profiel zette.
            "email": u.get("email"),
        }
