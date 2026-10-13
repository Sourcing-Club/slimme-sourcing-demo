"""Word-export van goedgekeurde kandidaten."""
from __future__ import annotations

import io
import re
import string
import time

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

INK = RGBColor(0x16, 0x20, 0x2B)
MUTED = RGBColor(0x56, 0x60, 0x6B)
ACCENT = RGBColor(0x1D, 0x4F, 0x7A)


def _shade(cell, hex_kleur: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_kleur)
    tcPr.append(shd)


def _anoniem_label(i: int) -> str:
    letters = string.ascii_uppercase
    return f"Kandidaat {letters[i] if i < 26 else i + 1}"


def _anonimiseer(tekst: str, k: dict) -> str:
    if not tekst:
        return tekst
    for deel in (k.get("naam") or "").split():
        if len(deel) > 2:
            tekst = re.sub(rf"\b{re.escape(deel)}\b", "[naam]", tekst)
    if k.get("email"):
        tekst = tekst.replace(k["email"], "[e-mail]")
    return tekst


def maak_docx(z: dict, kandidaten: list[dict], secties: set[str], anoniem: bool) -> bytes:
    doc = Document()
    stijl = doc.styles["Normal"]
    stijl.font.name = "Calibri"
    stijl.font.size = Pt(11)
    stijl.font.color.rgb = INK

    kop = doc.add_paragraph()
    r = kop.add_run("NVWA · INTERN" + (" · GEANONIMISEERD" if anoniem else ""))
    r.font.size = Pt(9)
    r.bold = True
    r.font.color.rgb = MUTED

    titel = doc.add_heading(f"Kandidatenoverzicht {z['titel']}", level=0)
    for run in titel.runs:
        run.font.color.rgb = INK

    meta = doc.add_paragraph()
    mr = meta.add_run(
        f"Gemaakt op {time.strftime('%d-%m-%Y')} · {len(kandidaten)} kandidaten · "
        f"landen: {', '.join(z.get('landen') or ['alle'])}"
    )
    mr.font.color.rgb = MUTED
    mr.font.size = Pt(10)

    waarschuwing = doc.add_paragraph()
    wr = waarschuwing.add_run(
        "Testdocument uit een onderzoeksdemo. De kandidaten komen uit een nep-netwerk en bestaan niet."
    )
    wr.italic = True
    wr.font.size = Pt(9)
    wr.font.color.rgb = RGBColor(0x8A, 0x3F, 0x10)

    doc.add_heading("Overzicht", level=1)
    tabel = doc.add_table(rows=1, cols=4)
    tabel.style = "Table Grid"
    for cel, tekst in zip(tabel.rows[0].cells, ["Kandidaat", "Land", "Match", "Belangrijkste reden"]):
        cel.text = tekst
        cel.paragraphs[0].runs[0].bold = True
        _shade(cel, "F1EFEA")
    for i, k in enumerate(kandidaten):
        rij = tabel.add_row().cells
        rij[0].text = _anoniem_label(i) if anoniem else (k.get("naam") or "")
        rij[1].text = k.get("land") or ""
        rij[2].text = f"{k.get('score') or 0}%"
        rij[3].text = _anonimiseer(k.get("reden") or "", k) if anoniem else (k.get("reden") or "")

    for i, k in enumerate(kandidaten):
        naam = _anoniem_label(i) if anoniem else k.get("naam")
        doc.add_heading(f"{i + 1}. {naam}", level=1)
        sub = doc.add_paragraph()
        sr = sub.add_run(f"{k.get('headline') or ''} · {k.get('stad') or ''}, {k.get('land') or ''} · match {k.get('score') or 0}%")
        sr.font.color.rgb = MUTED

        if "samenvatting" in secties and k.get("samenvatting"):
            doc.add_heading("Samenvatting", level=2)
            doc.add_paragraph(_anonimiseer(k["samenvatting"], k) if anoniem else k["samenvatting"])

        if "match" in secties and k.get("eis_resultaten"):
            doc.add_heading("Matchuitleg per eis", level=2)
            for r in k["eis_resultaten"]:
                p = doc.add_paragraph(style="List Bullet")
                p.add_run(f"{r['eis']}: ").bold = True
                p.add_run(f"{r['status'].lower()}")
                if r.get("uitleg"):
                    ur = p.add_run(f" – {_anonimiseer(r['uitleg'], k) if anoniem else r['uitleg']}")
                    ur.font.color.rgb = MUTED

        if "mail" in secties and k.get("mail_tekst"):
            doc.add_heading("Concept-benaderingsmail", level=2)
            p = doc.add_paragraph()
            p.add_run("Onderwerp: ").bold = True
            p.add_run(_anonimiseer(k.get("mail_onderwerp") or "", k) if anoniem else (k.get("mail_onderwerp") or ""))
            tekst = _anonimiseer(k["mail_tekst"], k) if anoniem else k["mail_tekst"]
            tabel_mail = doc.add_table(rows=1, cols=1)
            cel = tabel_mail.rows[0].cells[0]
            cel.text = tekst
            _shade(cel, "F4F3EF")
            if not k.get("mail_gecontroleerd"):
                n = doc.add_paragraph()
                nr = n.add_run("Let op: deze tekst is nog niet gecontroleerd door de recruiter.")
                nr.font.size = Pt(9)
                nr.font.color.rgb = RGBColor(0x8A, 0x3F, 0x10)

        if "notities" in secties and k.get("notitie"):
            doc.add_heading("Notitie van de recruiter", level=2)
            doc.add_paragraph(k["notitie"])

        if "bronnen" in secties:
            doc.add_heading("Bron", level=2)
            opgehaald = time.strftime("%d-%m-%Y %H:%M", time.localtime(k.get("opgehaald") or time.time()))
            bron = k.get("bron_type") or "ProNetwerk (testomgeving)"
            if anoniem:
                doc.add_paragraph(f"{bron}, geraadpleegd op {opgehaald}.")
            else:
                for b, u in zip(bron.split(" + "), (k.get("bron_url") or "").split()):
                    doc.add_paragraph(f"{b}: {u} (geraadpleegd op {opgehaald}).", style="List Bullet")

    doc.add_paragraph()
    voet = doc.add_paragraph()
    vr = voet.add_run(
        f"Opgesteld met hulp van {'AI' if any(k.get('beoordeeld_door') == 'ai' for k in kandidaten) else 'automatische regels'} "
        "en gecontroleerd door [naam recruiter]. De AI doet voorstellen; een medewerker neemt de beslissing."
    )
    vr.font.size = Pt(9)
    vr.font.color.rgb = MUTED
    voet.alignment = WD_ALIGN_PARAGRAPH.LEFT

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
