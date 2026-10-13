"""Vacaturetekst uit een bestand (PDF, Word, tekst, HTML) of een webpagina halen."""
from __future__ import annotations

import io
import re

import httpx
from bs4 import BeautifulSoup

import config

MAX_TEKENS = 30_000


def _opschonen(tekst: str) -> str:
    tekst = tekst.replace("\r", "")
    tekst = re.sub(r"[ \t ]+", " ", tekst)
    tekst = re.sub(r"\n\s*\n\s*\n+", "\n\n", tekst)
    return tekst.strip()[:MAX_TEKENS]


def _html(inhoud: str) -> str:
    soup = BeautifulSoup(inhoud, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "noscript", "svg", "form"]):
        tag.decompose()
    hoofd = soup.find("main") or soup.find("article") or soup.body or soup
    return hoofd.get_text("\n")


def uit_bestand(naam: str, inhoud: bytes) -> str:
    ext = naam.lower().rsplit(".", 1)[-1] if "." in naam else ""
    if ext == "pdf":
        from pypdf import PdfReader
        tekst = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(inhoud)).pages)
        if not tekst.strip():
            raise ValueError("Deze PDF bevat geen leesbare tekst (misschien een scan). Plak de tekst dan zelf.")
    elif ext == "docx":
        from docx import Document
        doc = Document(io.BytesIO(inhoud))
        delen = [p.text for p in doc.paragraphs]
        for tabel in doc.tables:
            for rij in tabel.rows:
                delen.append(" | ".join(c.text for c in rij.cells))
        tekst = "\n".join(delen)
    elif ext in ("html", "htm"):
        tekst = _html(inhoud.decode("utf-8", errors="replace"))
    elif ext in ("txt", "md", "text", ""):
        tekst = inhoud.decode("utf-8", errors="replace")
    elif ext == "doc":
        raise ValueError("Oude .doc-bestanden worden niet ondersteund. Sla het op als .docx of PDF.")
    else:
        raise ValueError(f"Bestandstype .{ext} wordt niet ondersteund. Gebruik PDF, Word (.docx), .txt of .html.")
    return _opschonen(tekst)


def uit_url(url: str) -> str:
    if not re.match(r"^https?://", url):
        raise ValueError("Geef een volledige link, beginnend met https://")
    r = httpx.get(url, headers={"User-Agent": config.USER_AGENT, "Accept-Language": "nl,en;q=0.8"}, follow_redirects=True, timeout=20)
    if r.status_code != 200:
        raise ValueError(f"De pagina gaf HTTP {r.status_code}.")
    soort = r.headers.get("content-type", "")
    if "pdf" in soort:
        return uit_bestand("vacature.pdf", r.content)
    return _opschonen(_html(r.text))
