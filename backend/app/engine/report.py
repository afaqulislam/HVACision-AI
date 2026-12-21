"""PDF assessment report generation.

Design system (applied to PDF): matches the HVACision web UI.
- Palette: bg #F6F5F1, surface #FFFFFF, text #181A1B, muted #6F7876, border #E6E4DE, accent #1F5C4E
- Typography: Instrument Serif (display) + Plus Jakarta Sans (body/labels) embedded from app assets
- Rules: clear hierarchy, left aligned, one accent color, no decorative gradients, no fake data
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# Match the web UI palette (warm paper + ink + moss accent).
BG = colors.HexColor("#F6F5F1")
SURFACE = colors.HexColor("#FFFFFF")
TEXT = colors.HexColor("#181A1B")
MUTED = colors.HexColor("#6F7876")
BORDER = colors.HexColor("#E6E4DE")
ACCENT = colors.HexColor("#1F5C4E")

_FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

def _register_fonts() -> dict[str, str]:
    # Use the same typography as the web UI (Instrument Serif + Plus Jakarta Sans).
    fonts = {
        "display": "Helvetica-Bold",
        "display-italic": "Helvetica-Oblique",
        "body": "Helvetica",
        "body-medium": "Helvetica",
        "body-semibold": "Helvetica-Bold",
        "body-bold": "Helvetica-Bold",
        "mono": "Courier",
    }
    candidates = [
        ("HV-Display", "InstrumentSerif-Regular.ttf", "display"),
        ("HV-Display-Italic", "InstrumentSerif-Italic.ttf", "display-italic"),
        ("HV-Body", "PlusJakartaSans-Regular.ttf", "body"),
        ("HV-Body-Medium", "PlusJakartaSans-Medium.ttf", "body-medium"),
        ("HV-Body-SemiBold", "PlusJakartaSans-SemiBold.ttf", "body-semibold"),
        ("HV-Body-Bold", "PlusJakartaSans-Bold.ttf", "body-bold"),
    ]
    for name, filename, key in candidates:
        path = _FONT_DIR / filename
        if path.exists():
            try:
                pdfmetrics.registerFont(TTFont(name, str(path)))
                fonts[key] = name
            except Exception:
                pass
    return fonts

SOURCE_LABELS = {
    "user-provided": "User provided",
    "measured": "Measured",
    "reference dataset": "Reference dataset",
    "assumed": "Assumed",
    "calculated": "Calculated",
}


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)), style)


def _fmt(value: Any, digits: int = 2) -> str:
    if value is None or value == "":
        return "Not provided"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (int, float)):
        n = float(value)
        s = f"{n:,.{digits}f}" if digits > 0 else f"{n:,.0f}"
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return s
    return str(value)


def _fmt_date(value: Any) -> str:
    if not value:
        return "Not recorded"
    raw = str(value).strip()
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00")).replace(microsecond=0)
        return dt.strftime("%d %B %Y, %H:%M UTC") if dt.tzinfo else dt.strftime("%d %B %Y, %H:%M")
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw[:26], fmt)
            return dt.strftime("%d %B %Y") if fmt == "%Y-%m-%d" else dt.strftime("%d %B %Y, %H:%M")
        except Exception:
            continue
    return raw


def _method_label(method_id: Any) -> str:
    raw = str(method_id or "Not recorded")
    mapping = {"SS-TOTAL-SENSIBLE-LATENT-v1": "Steady-state sensible and latent cooling load (v1)"}
    return mapping.get(raw, raw.replace("-", " ").replace("_", " ").strip().capitalize())


def _label(key: str) -> str:
    special = {"db": "DB", "wb": "WB", "rh": "RH", "m2": "m²", "m3": "m³", "kw": "kW", "id": "ID", "ach": "ACH", "lps": "L/s", "c": "C", "tr": "TR"}
    out = []
    for part in key.replace("_", " ").split():
        out.append(special.get(part.lower(), part.capitalize()))
    return " ".join(out)


def _source(key: str, sources: dict[str, Any], inputs: dict[str, Any]) -> str:
    if key in ("floor_area_m2", "volume_m3", "gross_wall_area_m2", "net_wall_area_m2"):
        return "Calculated"
    if inputs.get(key) in (None, ""):
        return "Not provided"
    return SOURCE_LABELS.get(str(sources.get(key, "assumed")), "Assumed")


def _box(content: list[list[Any]], widths: list[float], style: TableStyle) -> Table:
    t = Table(content, colWidths=widths, hAlign="LEFT")
    t.setStyle(style)
    return t


def _font(name: str, fallback: str) -> str:
    return name if name in pdfmetrics.getRegisteredFontNames() else fallback


def _data_table(rows: list[list[Any]], widths: list[float], accent_header: bool = True) -> Table:
    bold = _font("HV-Body-Bold", "Helvetica-Bold")
    regular = _font("HV-Body", "Helvetica")
    return _box(rows, widths, TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT if accent_header else TEXT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), bold),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 1), (-1, -1), regular),
        ("TEXTCOLOR", (0, 1), (-1, -1), TEXT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [SURFACE, BG]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDER),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))


def _kv(rows: list[list[Any]], widths: list[float]) -> Table:
    bold = _font("HV-Body-Bold", "Helvetica-Bold")
    regular = _font("HV-Body", "Helvetica")
    return _box(rows, widths, TableStyle([
        ("FONTNAME", (0, 0), (0, -1), bold),
        ("FONTNAME", (1, 0), (1, -1), regular),
        ("FONTNAME", (2, 0), (2, -1), bold),
        ("FONTNAME", (3, 0), (3, -1), regular),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (-1, -1), TEXT),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [SURFACE, BG]),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))


def _on_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(BG)
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.75)
    canvas.line(14 * mm, 12 * mm, A4[0] - 14 * mm, 12 * mm)
    canvas.setFillColor(MUTED)
    font_name = "HV-Body" if "HV-Body" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
    canvas.setFont(font_name, 8)
    canvas.drawString(14 * mm, 8.5 * mm, "HVACision AI  |  Preliminary cooling-load assessment")
    canvas.drawRightString(A4[0] - 14 * mm, 8.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_report_pdf(assessment: dict[str, Any]) -> bytes:
    project = assessment.get("project") or {}
    room = assessment.get("room") or {}
    calculation = assessment.get("calculation") or {}
    inputs = assessment.get("input_snapshot") or calculation.get("input_snapshot") or {}
    sources = inputs.get("input_sources") or {}
    capacity = assessment.get("capacity") or {}
    recommendations = assessment.get("recommendations") or []
    geometry = calculation.get("geometry") or {}
    conversions = calculation.get("conversions") or {}
    design = calculation.get("design_conditions") or {}

    F = _register_fonts()
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["BodyText"], fontName=F["body"], fontSize=10, leading=16, textColor=TEXT, spaceAfter=0)
    muted = ParagraphStyle("muted", parent=body, fontName=F["body"], fontSize=9, leading=14, textColor=MUTED)
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName=F["display"], fontSize=28, leading=32, textColor=TEXT, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName=F["body-bold"], fontSize=14, leading=20, textColor=TEXT, spaceBefore=16, spaceAfter=8)
    eyebrow = ParagraphStyle("eyebrow", parent=body, fontName=F["body-bold"], fontSize=8, leading=10, textColor=ACCENT, letterSpacing=1, spaceAfter=8)
    label = ParagraphStyle("label", parent=body, fontName=F["body-bold"], fontSize=7.5, leading=10, textColor=MUTED, letterSpacing=0.6)
    cell = ParagraphStyle("cell", parent=body, fontName=F["body"], fontSize=9, leading=13, textColor=TEXT)
    cell_m = ParagraphStyle("cellm", parent=cell, fontName=F["body"], textColor=MUTED)
    cell_b = ParagraphStyle("cellb", parent=cell, fontName=F["body-bold"])
    code = ParagraphStyle("code", parent=body, fontName=F["mono"], fontSize=8.5, leading=11, textColor=MUTED)

    project_name = str(project.get("project_name") or "Unknown project")
    room_name = str(room.get("room_name") or "Room")
    location = str(project.get("location") or "Not provided")
    created_at = _fmt_date(assessment.get("created_at") or project.get("created_at"))
    method_id = str(calculation.get("method_id") or "Not recorded")
    method_label = _method_label(method_id)

    story: list[Any] = []

    header = _box([[
        [_p("HVACISION AI", eyebrow),
         _p("Preliminary Cooling-Load Assessment", h1),
         _p("A traceable, single-room cooling-load estimate based on the saved calculation record. This document is for preliminary decision support only.", muted)],
        [_p("PROJECT", label), _p(project_name, body), Spacer(1, 2 * mm),
         _p("ROOM", label), _p(room_name, body), Spacer(1, 2 * mm),
         _p("CREATED", label), _p(created_at, body)]
    ]], [118 * mm, 64 * mm], TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("LINEABOVE", (0, 0), (-1, 0), 2, ACCENT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
    ]))
    story.append(header)
    story.append(Spacer(1, 6 * mm))

    story.append(_p("Key results", h2))
    metrics = _box([[
        [_p("TOTAL COOLING LOAD", label), Spacer(1, 1 * mm), _p(_fmt(conversions.get("total_kw", calculation.get("total_kw"))), ParagraphStyle("mv", parent=body, fontName=F["display"], fontSize=24, leading=28, textColor=TEXT)), _p("kW", muted)],
        [_p("SENSIBLE LOAD", label), Spacer(1, 1 * mm), _p(_fmt(conversions.get("sensible_kw")), ParagraphStyle("mv2", parent=body, fontName=F["display"], fontSize=24, leading=28, textColor=TEXT)), _p("kW", muted)],
        [_p("LATENT LOAD", label), Spacer(1, 1 * mm), _p(_fmt(conversions.get("latent_kw")), ParagraphStyle("mv3", parent=body, fontName=F["display"], fontSize=24, leading=28, textColor=TEXT)), _p("kW", muted)],
        [_p("EQUIVALENT SIZE", label), Spacer(1, 1 * mm), _p(_fmt(conversions.get("total_tr", calculation.get("total_tr"))), ParagraphStyle("mv4", parent=body, fontName=F["display"], fontSize=24, leading=28, textColor=TEXT)), _p("TR", muted)],
    ]], [45.5 * mm] * 4, TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(metrics)
    story.append(Spacer(1, 2 * mm))
    story.append(_p(f"Method: {method_label}", muted))
    story.append(_p(f"Method ID: {method_id}", code))

    story.append(_p("1. Project and room details", h2))
    story.append(_kv([
        [_p("Project name", cell_b), _p(project_name, cell), _p("Building type", cell_b), _p(_label(str(project.get("building_type", "Unknown"))), cell)],
        [_p("Location", cell_b), _p(location, cell), _p("Room name", cell_b), _p(room_name, cell)],
        [_p("Floor level", cell_b), _p(str(inputs.get("floor_level") or "Not provided"), cell), _p("Assessment date", cell_b), _p(created_at, cell)],
    ], [32 * mm, 59 * mm, 32 * mm, 59 * mm]))

    story.append(_p("2. Inputs and source labels", h2))
    input_rows = [[_p("Input", cell_b), _p("Value", cell_b), _p("Source", cell_b)]]
    input_fields = [
        ("length_m", "m"), ("width_m", "m"), ("height_m", "m"), ("floor_area_m2", "m²"), ("volume_m3", "m³"),
        ("wall_type", ""), ("roof_type", ""), ("window_area_m2", "m²"), ("orientation", ""), ("glazing_type", ""), ("shading_type", ""),
        ("occupants", "persons"), ("lighting_w", "W"), ("equipment_w", "W"),
        ("indoor_db_c", "°C"), ("indoor_rh_pct", "%"), ("outdoor_db_c", "°C"), ("outdoor_wb_c", "°C"), ("outdoor_rh_pct", "%"),
        ("ventilation_lps_per_person", "L/s per person"), ("infiltration_ach", "ACH"),
    ]
    for key, unit in input_fields:
        value = geometry.get(key, inputs.get(key))
        src = _source(key, sources, inputs)
        value_text = "Not provided" if value in (None, "") else f"{_fmt(value)} {unit}".strip()
        input_rows.append([_p(_label(key), cell), _p(value_text, cell), _p(src, cell_m)])
    story.append(_data_table(input_rows, [76 * mm, 64 * mm, 42 * mm]))
    story.append(Spacer(1, 2 * mm))
    story.append(_p("Every input is shown with its source label. Missing values are marked as not provided.", muted))

    story.append(_p("3. Load breakdown", h2))
    story.append(_p(f"Outdoor {_fmt(design.get('outdoor_db_c'))} °C DB  |  Indoor {_fmt(design.get('indoor_db_c'))} °C DB  |  Temperature difference {_fmt(design.get('delta_t_k'))} K", muted))
    story.append(Spacer(1, 2 * mm))
    b_rows = [[_p("Contributor", cell_b), _p("Sensible (W)", cell_b), _p("Latent (W)", cell_b), _p("Total (W)", cell_b)]]
    for item in calculation.get("component_breakdown", []):
        b_rows.append([_p(item.get("label", item.get("key", "")), cell), _p(_fmt(item.get("sensible_w", 0)), cell), _p(_fmt(item.get("latent_w", 0)), cell), _p(_fmt(item.get("total_w", 0)), cell_b)])
    if len(b_rows) == 1:
        b_rows.append([_p("No breakdown data", cell_m), _p("—", cell_m), _p("—", cell_m), _p("—", cell_m)])
    story.append(_data_table(b_rows, [86 * mm, 32 * mm, 32 * mm, 32 * mm]))

    story.append(_p("4. Calculated cooling load", h2))
    story.append(_data_table([
        [_p("Load component", cell_b), _p("Watts", cell_b), _p("Kilowatts", cell_b), _p("BTU/h", cell_b), _p("TR", cell_b)],
        [_p("Sensible", cell), _p(_fmt(calculation.get("sensible_load_w", 0)), cell), _p(_fmt(conversions.get("sensible_kw")), cell), _p("—", cell_m), _p("—", cell_m)],
        [_p("Latent", cell), _p(_fmt(calculation.get("latent_load_w", 0)), cell), _p(_fmt(conversions.get("latent_kw")), cell), _p("—", cell_m), _p("—", cell_m)],
        [_p("Total", cell_b), _p(_fmt(calculation.get("total_load_w", 0)), cell_b), _p(_fmt(conversions.get("total_kw"), 3), cell_b), _p(_fmt(conversions.get("total_btu_h"), 1), cell_b), _p(_fmt(conversions.get("total_tr"), 3), cell_b)],
    ], [38 * mm, 34 * mm, 34 * mm, 40 * mm, 36 * mm]))
    story.append(Spacer(1, 2 * mm))
    story.append(_p("Conversion basis: 1 TR = 12,000 BTU/h = 3.517 kW.", muted))

    story.append(_p("5. Capacity guidance", h2))
    story.append(_p(capacity.get("explanation") or capacity.get("reason") or "No guidance available.", body))
    if capacity.get("recommended"):
        rng = capacity.get("capacity_range_kw") or {}
        story.append(Spacer(1, 2 * mm))
        story.append(_kv([
            [_p("Recommended range", cell_b), _p(f"{_fmt(rng.get('min'))} to {_fmt(rng.get('max'))} kW", cell), _p("Selected nominal", cell_b), _p(f"{_fmt(capacity.get('selected_capacity_tr'), 1)} TR ({_fmt(capacity.get('selected_capacity_kw'))} kW)", cell)],
            [_p("Difference from load", cell_b), _p(f"{_fmt(capacity.get('difference_kw'))} kW ({_fmt(capacity.get('difference_pct'), 1)}%)", cell), _p("Flags", cell_b), _p(", ".join(capacity.get("flags") or ["None"]), cell)],
        ], [36 * mm, 55 * mm, 32 * mm, 59 * mm]))

    story.append(_p("6. Energy-efficiency recommendations", h2))
    r_rows = [[_p("Priority", cell_b), _p("Contributor", cell_b), _p("Recommendation", cell_b)]]
    for rec in recommendations:
        r_rows.append([_p(str(rec.get("priority", "")), cell), _p(rec.get("contributor_label", ""), cell_b), _p(rec.get("description", ""), cell)])
    if len(r_rows) == 1:
        r_rows.append([_p("—", cell_m), _p("No recommendations", cell_m), _p("No recommendation data was available.", cell_m)])
    story.append(_data_table(r_rows, [20 * mm, 48 * mm, 114 * mm], accent_header=True))
    story.append(Spacer(1, 2 * mm))
    story.append(_p("Recommendations are ranked by calculated contribution. No exact energy or cost savings are claimed.", muted))

    lim = list(calculation.get("method_limits") or [])
    lim += [
        "Preliminary decision-support tool only. Not a substitute for a qualified mechanical engineer, certified HVAC design, or a full professional load calculation.",
        "Material properties, solar values, and design conditions may include demonstration assumptions pending engineering review.",
        "AI-generated explanations do not alter deterministic calculation results.",
    ]
    l_rows = [[_p("No.", cell_b), _p("Limitation / note", cell_b)]]
    for i, item in enumerate(lim, 1):
        l_rows.append([_p(str(i), cell), _p(item, cell)])
    story.append(Spacer(1, 2 * mm))
    story.append(_p("7. Limitations and disclaimer", h2))
    story.append(Spacer(1, 1 * mm))
    story.append(_data_table(l_rows, [16 * mm, 166 * mm], accent_header=False))

    assumptions = calculation.get("assumptions") or []
    if assumptions:
        story.append(_p("Assumptions recorded with this calculation", h2))
        for a in assumptions:
            story.append(_p(f"• {a}", muted))

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
                            title="HVACision AI Preliminary Assessment", author="HVACision AI")
    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    return buf.getvalue()
