"""Resultaten van verschillende bronnen samenvoegen en ontdubbelen, zoals voeg_toe() in kandidaten_bulk.py.

De sleutel is de profiellink (bij LinkedIn de slug), nooit de naam: twee mensen kunnen dezelfde naam hebben.
"""

from dataclasses import dataclass, field
from urllib.parse import urlsplit

from app.sources.base import Profile, SourceResult
from app.sources.linkedin_xray import COUNTRY_LABELS
from app.sources.profiles import url_key

_TEXT_FIELDS = ("name", "email", "job_title", "company", "location")
_SOURCE_LABELS = {"linkedin.com": "LinkedIn-profiel", "orcid.org": "ORCID-profiel", "github.com": "GitHub-profiel"}


@dataclass
class MergedProfile:
    profile: Profile
    # (bron-id, profiellink) per bron die dit profiel vond.
    sources: list[tuple[str, str]] = field(default_factory=list)


def merge_results(results: list[tuple[str, SourceResult]]) -> list[MergedProfile]:
    """Eén profiel per persoon. Lege velden worden aangevuld; bij het fragment en de details wint de langste tekst."""
    merged: dict[str, MergedProfile] = {}
    for source_id, result in results:
        for profile in result.profiles:
            if not profile.profile_url:
                continue
            key = url_key(profile.profile_url)
            item = merged.get(key)
            if item is None:
                merged[key] = MergedProfile(profile.model_copy(deep=True), [(source_id, profile.profile_url)])
                continue
            current = item.profile
            for name in _TEXT_FIELDS:
                if not getattr(current, name) and getattr(profile, name):
                    setattr(current, name, getattr(profile, name))
            if len(profile.snippet) > len(current.snippet):
                current.snippet = profile.snippet
            for label, value in profile.details.items():
                if len(value) > len(current.details.get(label, "")):
                    current.details[label] = value
            if (source_id, profile.profile_url) not in item.sources:
                item.sources.append((source_id, profile.profile_url))
    return list(merged.values())


def country_of(profile: Profile) -> str:
    """Het land in het Nederlands: uit het LinkedIn-subdomein (nl.linkedin.com), anders uit de locatie."""
    host = (urlsplit(profile.profile_url).hostname or "").lower()
    subdomain = host.split(".")[0]
    if host.endswith(".linkedin.com") and subdomain in COUNTRY_LABELS and subdomain != "all":
        return COUNTRY_LABELS[subdomain]
    if "," in profile.location:
        return profile.location.rsplit(",", 1)[1].strip()
    return ""


def headline(job_title: str, company: str) -> str:
    """'Inspecteur natuur bij Provincie Voorbeeld', of wat er van die twee bekend is."""
    if job_title and company:
        return f"{job_title} bij {company}"
    return job_title or company


def source_label(url: str) -> str:
    """Wat de recruiter bij de link ziet, bijv. 'LinkedIn-profiel'."""
    host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
    for domain, label in _SOURCE_LABELS.items():
        if host == domain or host.endswith("." + domain):
            return label
    return f"Website ({host})" if host else "Website"
