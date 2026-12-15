"""Het zoekprofiel dat de recruiter op scherm 3 heeft gecontroleerd en bewerkt, netjes maken voordat we ermee zoeken."""

from app.schemas.vacancies import VacancyProfile, VacancyRequirement, unique_terms


def normalize_profile(profile: VacancyProfile) -> VacancyProfile:
    """Zonder dubbele spaties, dubbele zoektermen en dubbele eisen. De volgorde van de zoektermen blijft."""
    terms = unique_terms(profile.search_terms)
    # Een Engelse term die al bij de Nederlandse staat, voegt niets toe.
    english = unique_terms([*terms, *profile.search_terms_english])[len(terms) :]
    requirements: list[VacancyRequirement] = []
    labels: set[str] = set()
    for requirement in profile.requirements:
        label = " ".join(requirement.label.split())
        if label.casefold() not in labels:
            labels.add(label.casefold())
            requirements.append(requirement.model_copy(update={"label": label}))
    return profile.model_copy(
        update={
            "vacancy_title": " ".join(profile.vacancy_title.split()),
            "search_terms": terms,
            "search_terms_english": english,
            "requirements": requirements,
        }
    )
