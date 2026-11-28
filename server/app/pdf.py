"""Bilingual prescription slip as a PDF (fpdf2 + HarfBuzz shaping for Devanagari).

Fonts are bundled in app/assets/fonts (SIL Open Font License), so this works
offline and inside Docker with no system fonts.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fpdf import FPDF
from sqlmodel import Session as DbSession, select

from .models import Doctor, Finding, Session as PatientSession
from .paths import ASSETS_DIR
from .schemas import PrescriptionOut

IST = timezone(timedelta(hours=5, minutes=30))

INK = (22, 32, 74)        # #16204A text
STAMP = (43, 63, 160)     # #2B3FA0 brand ink
MUTED = (90, 99, 130)
LINE = (214, 219, 233)
MARIGOLD = (242, 162, 12)
SOFT = (243, 245, 250)

_SEX = {"M": "Male / पुरुष", "F": "Female / महिला", "O": "Other / अन्य"}
_FORM_EN = {
    "tablet": "Tablet", "capsule": "Capsule", "syrup": "Syrup", "drops": "Drops",
    "injection": "Injection", "cream": "Cream", "ointment": "Ointment",
}
_TIMING_EN = {
    "after_food": "After food", "before_food": "Before food",
    "with_food": "With food", "empty_stomach": "Empty stomach",
}


class _Slip(FPDF):
    footer_note = ""

    def footer(self) -> None:
        self.set_y(-16)
        self.set_draw_color(*LINE)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(2)
        self.set_font("Mukta", "", 8)
        self.set_text_color(*MUTED)
        self.cell(150, 4, self.footer_note)
        self.cell(30, 4, f"Page {self.page_no()}", align="R")


def _new_pdf() -> _Slip:
    pdf = _Slip(format="A4", unit="mm")
    fonts = ASSETS_DIR / "fonts"
    pdf.add_font("Mukta", "", str(fonts / "Mukta_400Regular.ttf"))
    pdf.add_font("Mukta", "B", str(fonts / "Mukta_700Bold.ttf"))
    pdf.add_font("MuktaSemi", "", str(fonts / "Mukta_600SemiBold.ttf"))
    pdf.add_font("Tiro", "", str(fonts / "TiroDevanagariHindi_400Regular.ttf"))
    # Script must be explicit: lines like "Paracetamol 500 mg की एक गोली" start in Latin,
    # and auto-detection would then skip Devanagari vowel reordering (दिन -> दनि).
    pdf.set_text_shaping(use_shaping_engine=True, script="deva", language="hin")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(True, margin=22)
    return pdf


def _label(pdf: FPDF, text: str) -> None:
    pdf.set_font("MuktaSemi", "", 9)
    pdf.set_text_color(*MUTED)
    pdf.cell(0, 5, text, new_x="LMARGIN", new_y="NEXT")


def _slot_dot(pdf: FPDF, x: float, y: float, on: bool) -> None:
    r = 2.1
    if on:
        pdf.set_fill_color(*STAMP)
        pdf.set_draw_color(*STAMP)
        pdf.ellipse(x - r, y - r, 2 * r, 2 * r, style="FD")
    else:
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.4)
        pdf.ellipse(x - r, y - r, 2 * r, 2 * r, style="D")
        pdf.set_line_width(0.2)


def build_prescription_pdf(
    db: DbSession,
    ps: PatientSession,
    rx: PrescriptionOut,
    doctor: Optional[Doctor],
) -> bytes:
    pdf = _new_pdf()
    when = (rx.approved_at or datetime.now(timezone.utc)).astimezone(IST)
    pdf.footer_note = (
        "Written by the doctor. Lakshan Setu records the patient's words and explains the "
        "prescription; it does not diagnose or prescribe."
    )
    pdf.add_page()

    # ── Header: brand on the left, doctor on the right ──────────────────────
    top = pdf.get_y()
    pdf.set_font("Tiro", "", 22)
    pdf.set_text_color(*STAMP)
    pdf.cell(90, 10, "लक्षण सेतु", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Mukta", "", 9)
    pdf.set_text_color(*MUTED)
    pdf.cell(90, 5, "Lakshan Setu  |  दवाई की पर्ची  |  Prescription", new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(105, top)
    pdf.set_font("Mukta", "B", 13)
    pdf.set_text_color(*INK)
    pdf.cell(90, 7, doctor.name if doctor else "Doctor", align="R", new_x="LEFT", new_y="NEXT")
    pdf.set_font("Mukta", "", 9)
    pdf.set_text_color(*MUTED)
    for line in filter(None, [
        doctor.specialty if doctor else "",
        doctor.clinic if doctor else "",
        f"Reg. no. {doctor.reg_no}" if doctor and doctor.reg_no else "",
    ]):
        pdf.set_x(105)
        pdf.cell(90, 4.5, line, align="R", new_x="LEFT", new_y="NEXT")

    pdf.set_y(max(pdf.get_y(), top + 18) + 3)
    pdf.set_draw_color(*STAMP)
    pdf.set_line_width(0.6)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(4)

    # ── Patient strip ───────────────────────────────────────────────────────
    y = pdf.get_y()
    pdf.set_fill_color(*SOFT)
    pdf.rect(15, y, 180, 16, style="F")
    cols = [
        ("Patient / मरीज़", ps.name or "—", 52),
        ("Age / उम्र", f"{ps.age} years" if ps.age is not None else "—", 24),
        ("Sex / लिंग", _SEX.get(ps.sex or "", "—"), 34),
        ("Token", f"#{ps.token_no}", 16),
        ("Date / तारीख़", when.strftime("%d %b %Y, %I:%M %p"), 50),
    ]
    x = 18
    for label, value, w in cols:
        pdf.set_xy(x, y + 2)
        pdf.set_font("Mukta", "", 8)
        pdf.set_text_color(*MUTED)
        pdf.cell(w, 4, label)
        pdf.set_xy(x, y + 7)
        pdf.set_font("Mukta", "B", 11)
        pdf.set_text_color(*INK)
        pdf.cell(w, 6, value)
        x += w
    pdf.set_y(y + 21)

    # ── What the patient told us ────────────────────────────────────────────
    findings = list(db.exec(select(Finding).where(Finding.session_id == ps.id).order_by(Finding.id)))
    if findings:
        _label(pdf, "Symptoms in the patient's words / मरीज़ ने बताया")
        pdf.set_text_color(*INK)
        for f in findings[:8]:
            pdf.set_font("Mukta", "B", 10)
            label = f.label_en.rstrip("?")
            extra = f", {f.duration}" if f.duration else ""
            pdf.cell(70, 5.5, f"{label}{extra}")
            pdf.set_font("Mukta", "", 10)
            pdf.set_text_color(*MUTED)
            pdf.cell(0, 5.5, f"“{f.patient_words}”", new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(*INK)
        pdf.ln(3)

    # ── Rx table ────────────────────────────────────────────────────────────
    pdf.set_font("Tiro", "", 20)
    pdf.set_text_color(*STAMP)
    pdf.cell(0, 10, "Rx", new_x="LMARGIN", new_y="NEXT")

    widths = [8, 64, 15, 15, 15, 33, 30]
    heads = ["#", "Medicine / दवाई", "सुबह", "दोपहर", "रात", "When / कब", "For / कितने दिन"]
    pdf.set_font("MuktaSemi", "", 9)
    pdf.set_text_color(*MUTED)
    pdf.set_draw_color(*LINE)
    for w, h in zip(widths, heads):
        pdf.cell(w, 7, h, border="B", align="C" if h in ("सुबह", "दोपहर", "रात", "#") else "L")
    pdf.ln(7)

    if not rx.items:
        pdf.set_font("Mukta", "", 10)
        pdf.set_text_color(*MUTED)
        pdf.cell(0, 8, "No medicines. Please follow the advice below.", new_x="LMARGIN", new_y="NEXT")

    for idx, item in enumerate(rx.items, start=1):
        if pdf.get_y() > 250:
            pdf.add_page()
        row_y = pdf.get_y() + 1
        pdf.set_xy(15, row_y)
        pdf.set_font("Mukta", "", 10)
        pdf.set_text_color(*MUTED)
        pdf.cell(widths[0], 6, str(idx), align="C")
        pdf.set_font("Mukta", "B", 11)
        pdf.set_text_color(*INK)
        name = item.medicine + (f" {item.strength}" if item.strength else "")
        pdf.cell(widths[1], 6, name)
        sx = 15 + widths[0] + widths[1]
        for key, w in zip(("morning", "afternoon", "night"), widths[2:5]):
            _slot_dot(pdf, sx + w / 2, row_y + 3, item.slots.get(key, False))
            sx += w
        pdf.set_xy(sx, row_y)
        pdf.set_font("Mukta", "", 9.5)
        pdf.cell(widths[5], 6, _TIMING_EN.get(item.timing, "—"))
        pdf.cell(widths[6], 6, item.duration_en or "—", new_x="LMARGIN", new_y="NEXT")

        pdf.set_x(15 + widths[0])
        pdf.set_font("Mukta", "", 8.5)
        pdf.set_text_color(*MUTED)
        dose = f"{item.dose_count} {_FORM_EN.get(item.form, item.form).lower()}"
        pdf.cell(widths[1], 4.5, dose, new_x="LMARGIN", new_y="NEXT")

        pdf.set_x(15 + widths[0])
        pdf.set_font("Mukta", "", 10.5)
        pdf.set_text_color(*INK)
        pdf.multi_cell(sum(widths[1:]), 5.5, item.explain_hi, new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(*LINE)
        pdf.line(15, pdf.get_y() + 1.5, 195, pdf.get_y() + 1.5)
        pdf.ln(3)

    # ── Advice and follow-up ────────────────────────────────────────────────
    if rx.advice or rx.follow_up_hi or rx.notes_en:
        pdf.ln(3)
        _label(pdf, "Advice / सलाह")
        for a in rx.advice:
            pdf.set_font("Mukta", "", 11)
            pdf.set_text_color(*INK)
            pdf.cell(5, 6, "•")
            pdf.cell(85, 6, a.hi)
            pdf.set_font("Mukta", "", 9)
            pdf.set_text_color(*MUTED)
            pdf.cell(0, 6, a.en, new_x="LMARGIN", new_y="NEXT")
        if rx.notes_en:
            pdf.set_font("Mukta", "", 10)
            pdf.set_text_color(*INK)
            pdf.multi_cell(0, 5.5, f"Doctor's note: {rx.notes_en}", new_x="LMARGIN", new_y="NEXT")
        if rx.follow_up_hi:
            pdf.ln(2)
            y = pdf.get_y()
            pdf.set_fill_color(255, 243, 214)
            pdf.rect(15, y, 180, 10, style="F")
            pdf.set_fill_color(*MARIGOLD)
            pdf.rect(15, y, 1.6, 10, style="F")
            pdf.set_xy(20, y + 2)
            pdf.set_font("Mukta", "B", 11)
            pdf.set_text_color(*INK)
            pdf.cell(90, 6, rx.follow_up_hi)
            pdf.set_font("Mukta", "", 9.5)
            pdf.set_text_color(*MUTED)
            pdf.cell(0, 6, f"Review after {rx.follow_up_days} days", new_x="LMARGIN", new_y="NEXT")
            pdf.set_y(y + 12)

    # ── Signature ───────────────────────────────────────────────────────────
    if pdf.get_y() > 240:
        pdf.add_page()
    pdf.set_y(max(pdf.get_y() + 10, 228))
    pdf.set_x(125)
    pdf.set_draw_color(*INK)
    pdf.line(125, pdf.get_y(), 195, pdf.get_y())
    pdf.ln(1.5)
    pdf.set_x(125)
    pdf.set_font("Mukta", "B", 10.5)
    pdf.set_text_color(*INK)
    pdf.cell(70, 5, doctor.name if doctor else "Doctor", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(125)
    pdf.set_font("Mukta", "", 8.5)
    pdf.set_text_color(*MUTED)
    pdf.cell(70, 4.5, f"Sent to patient {when.strftime('%d %b %Y, %I:%M %p')} IST", align="R")

    return bytes(pdf.output())
