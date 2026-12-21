"""PDF assessment report generation.

Builds a clean, professional report from the saved assessment record.
All numbers come from the stored calculation so the PDF and dashboard agree.
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK = colors.HexColor("#181A1B")
INK_SOFT = colors.HexColor("#3F474A")
ACCENT = colors.HexColor("#1F5C4E")
ACCENT_SOFT = colors.HexColor("#E7F1EE")
COPPER = colors.HexColor("#C47A2C")
COPPER_SOFT = colors.HexColor("#FBF4EC")
PAPER = colors.HexColor("#F7F6F2")
LINE = colors.HexColor("#E6E4DE")
MUTED = colors.HexColor("#6F7876")
WHITE = colors.white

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
        if digits == 0:
            return f"{n:,.0f}"
        s = f"{n:,.{digits}f}"
        # trim trailing zeros for cleaner look
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return s
    return str(value)


def _fmt_date(value: Any) -> str:
    if not value:
        return "Not recorded"
    raw = str(value).strip()
    for parser in (lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")),):
        try:
            dt = parser(raw).replace(microsecond=0)
            if dt.tzinfo:
                return dt.strftime("%d %B %Y, %H:%M UTC")
            return dt.strftime("%d %B %Y, %H:%M")
        except Exception:
            pass
    # fallback: try common formats
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw[:26], fmt)
            if fmt == "%Y-%m-%d":
                return dt.strftime("%d %B %Y")
            return dt.strftime("%d %B %Y, %H:%M")
        except Exception:
            continue
    return raw


def _method_label(method_id: Any) -> str:
    raw = str(method_id or "Not recorded")
    mapping = {
        "SS-TOTAL-SENSIBLE-LATENT-v1": "Steady-state sensible and latent cooling load (v1)",
    }
    return mapping.get(raw, raw.replace("-", " ").replace("_", " ").strip().capitalize())


def _label_friendly(key: str) -> str:
    special = {
        "db": "DB", "wb": "WB", "rh": "RH", "m2": "m2", "kw": "kW", "w": "W", "id": "ID", "ach": "ACH",
        "lps": "L/s", "c": "C",
    }
    parts = key.replace("_", " ").strip().split()
    out = []
    for p in parts:
        low = p.lower()
        if low in special:
            out.append(special[low])
        else:
            out.append(p.capitalize())
    return " ".join(out)


def _source_label(key: str, sources: dict[str, Any], inputs: dict[str, Any], geometry: dict[str, Any]) -> str:
    if key in ("floor_area_m2", "volume_m3", "gross_wall_area_m2", "net_wall_area_m2"):
        return "Calculated"
    val = inputs.get(key)
    if val is None or val == "":
        return "Not provided"
    raw = sources.get(key, "assumed")
    return SOURCE_LABELS.get(str(raw), _label_friendly(str(raw)))


def _kv_table(rows: list[list[Any]], widths: list[float]) -> Table:
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), 8.6),
        ("TEXTCOLOR", (0,0), (-1,-1), INK_SOFT),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [WHITE, PAPER]),
        ("LINEBELOW", (0,0), (-1,-1), 0.4, LINE),
        ("LEFTPADDING", (0,0), (-1,-1), 7),
        ("RIGHTPADDING", (0,0), (-1,-1), 7),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
    ]))
    return t


def _data_table(data: list[list[Any]], widths: list[float], header_bg=INK) -> Table:
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), header_bg),
        ("TEXTCOLOR", (0,0), (-1,0), WHITE),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("TEXTCOLOR", (0,1), (-1,-1), INK_SOFT),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [WHITE, PAPER]),
        ("LINEBELOW", (0,1), (-1,-1), 0.4, LINE),
        ("LEFTPADDING", (0,0), (-1,-1), 7),
        ("RIGHTPADDING", (0,0), (-1,-1), 7),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
    ]))
    return t


def _metric_card(label: str, value: str, unit: str, styles: dict[str, ParagraphStyle]) -> Table:
    inner = Table([
        [_p(label.upper(), styles["metric_label"])],
        [_p(value, styles["metric_value"])],
        [_p(unit, styles["metric_unit"])],
    ], colWidths=[38*mm])
    inner.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), WHITE),
        ("BOX", (0,0), (-1,-1), 0.6, LINE),
        ("LINEABOVE", (0,0), (-1,0), 2, ACCENT),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
        ("TOPPADDING", (0,0), (0,0), 8),
        ("BOTTOMPADDING", (0,0), (0,0), 2),
        ("TOPPADDING", (0,1), (0,1), 0),
        ("BOTTOMPADDING", (0,1), (0,1), 0),
        ("TOPPADDING", (0,2), (0,2), 2),
        ("BOTTOMPADDING", (0,2), (0,2), 8),
    ]))
    return inner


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

    ss = getSampleStyleSheet()
    S = {
        "eyebrow": ParagraphStyle("eyebrow", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=7.5, leading=10, textColor=ACCENT, letterSpacing=1.4, spaceAfter=6),
        "title": ParagraphStyle("title", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=26, leading=30, textColor=INK, spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.5, leading=14, textColor=MUTED, spaceAfter=0),
        "meta": ParagraphStyle("meta", parent=ss["BodyText"], fontName="Helvetica", fontSize=8.5, leading=13, textColor=MUTED, alignment=TA_RIGHT),
        "meta_label": ParagraphStyle("meta_label", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=7, leading=10, textColor=MUTED, alignment=TA_RIGHT, letterSpacing=0.8),
        "section": ParagraphStyle("section", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=14, textColor=INK, spaceBefore=14, spaceAfter=7),
        "body": ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=9, leading=14, textColor=INK_SOFT, spaceAfter=4),
        "small": ParagraphStyle("small", parent=ss["BodyText"], fontName="Helvetica", fontSize=8, leading=12, textColor=MUTED, spaceAfter=2),
        "cell": ParagraphStyle("cell", parent=ss["BodyText"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=INK_SOFT),
        "cell_bold": ParagraphStyle("cell_bold", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=8.5, leading=12, textColor=INK),
        "metric_label": ParagraphStyle("metric_label", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=6.8, leading=9, textColor=MUTED, letterSpacing=0.8),
        "metric_value": ParagraphStyle("metric_value", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=INK),
        "metric_unit": ParagraphStyle("metric_unit", parent=ss["BodyText"], fontName="Helvetica", fontSize=8, leading=10, textColor=MUTED),
        "disclaimer": ParagraphStyle("disclaimer", parent=ss["BodyText"], fontName="Helvetica", fontSize=8, leading=12, textColor=INK_SOFT),
    }

    created_at = _fmt_date(assessment.get("created_at") or project.get("created_at"))
    method_id = calculation.get("method_id") or "Not recorded"
    method_label = _method_label(method_id)
    project_name = str(project.get("project_name") or "Unknown project")
    room_name = str(room.get("room_name") or "Room")
    location = str(project.get("location") or "Not provided")

    # Cover/header
    meta_block = Table([
        [_p("PROJECT", S["meta_label"])],
        [_p(project_name, S["meta"])],
        [_p("ROOM", S["meta_label"])],
        [_p(room_name, S["meta"])],
        [_p("CREATED", S["meta_label"])],
        [_p(created_at, S["meta"])],
    ], colWidths=[60*mm])
    meta_block.setStyle(TableStyle([
        ("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),
        ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),2),
        ("TOPPADDING",(0,2),(0,2),5),("TOPPADDING",(0,4),(0,4),5),
    ]))

    header = Table([[
        [ _p("HVACISION AI", S["eyebrow"]),
          _p("Preliminary Cooling-Load Assessment", S["title"]),
          _p("A traceable, single-room cooling-load estimate based on the saved calculation record. This document is decision support, not a certified HVAC design.", S["subtitle"]),
        ],
        meta_block
    ]], colWidths=[110*mm, 60*mm])
    header.setStyle(TableStyle([
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),
        ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0),
    ]))

    story: list[Any] = [header, Spacer(1, 5*mm)]
    story.append(Table([[""]], colWidths=[170*mm], style=TableStyle([("LINEBELOW",(0,0),(-1,-1),0.8,LINE)])))
    story.append(Spacer(1, 5*mm))

    # Key results
    total_kw = _fmt(conversions.get("total_kw", calculation.get("total_kw")), 2)
    sensible_kw = _fmt(conversions.get("sensible_kw"), 2)
    latent_kw = _fmt(conversions.get("latent_kw"), 2)
    total_tr = _fmt(conversions.get("total_tr", calculation.get("total_tr")), 2)
    metrics = Table([[
        _metric_card("Total cooling load", total_kw, "kW", S),
        _metric_card("Sensible load", sensible_kw, "kW", S),
        _metric_card("Latent load", latent_kw, "kW", S),
        _metric_card("Equivalent size", total_tr, "TR", S),
    ]], colWidths=[42.5*mm]*4)
    metrics.setStyle(TableStyle([
        ("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),
        ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
    ]))
    story += [_p("Key results", S["section"]), metrics]
    story.append(Spacer(1, 2*mm))
    story.append(_p(f"Method: {method_label} ({method_id}).  Location: {location}.", S["small"]))

    # 1. Project details
    detail_rows = [
        [_p("Project name", S["cell_bold"]), _p(project_name, S["cell"]), _p("Building type", S["cell_bold"]), _p(_label_friendly(str(project.get("building_type","Unknown"))), S["cell"])],
        [_p("Location", S["cell_bold"]), _p(location, S["cell"]), _p("Room name", S["cell_bold"]), _p(room_name, S["cell"])],
        [_p("Floor level", S["cell_bold"]), _p(str(inputs.get("floor_level") or "Not provided"), S["cell"]), _p("Assessment date", S["cell_bold"]), _p(created_at, S["cell"])],
    ]
    story += [_p("1. Project and room details", S["section"]), _kv_table(detail_rows, [30*mm,55*mm,30*mm,55*mm])]

    # 2. Inputs
    input_rows = [[_p("Input", S["cell_bold"]), _p("Value", S["cell_bold"]), _p("Source", S["cell_bold"])]]
    input_fields = [
        ("length_m", "m"), ("width_m", "m"), ("height_m", "m"),
        ("floor_area_m2", "m2"), ("volume_m3", "m3"),
        ("wall_type", ""), ("roof_type", ""), ("window_area_m2", "m2"),
        ("orientation", ""), ("glazing_type", ""), ("shading_type", ""),
        ("occupants", "persons"), ("lighting_w", "W"), ("equipment_w", "W"),
        ("indoor_db_c", "deg C"), ("indoor_rh_pct", "%"),
        ("outdoor_db_c", "deg C"), ("outdoor_wb_c", "deg C"), ("outdoor_rh_pct", "%"),
        ("ventilation_lps_per_person", "L/s per person"), ("infiltration_ach", "ACH"),
    ]
    for key, unit in input_fields:
        value = geometry.get(key, inputs.get(key))
        source = _source_label(key, sources, inputs, geometry)
        if value is None or value == "":
            value_text = "Not provided"
        else:
            value_text = _fmt(value)
            if unit:
                value_text = f"{value_text} {unit}"
        input_rows.append([_p(_label_friendly(key), S["cell"]), _p(value_text, S["cell"]), _p(source, S["cell"])])
    story += [
        _p("2. Inputs and source labels", S["section"]),
        _data_table(input_rows, [72*mm, 58*mm, 40*mm]),
        Spacer(1, 1.5*mm),
        _p("Every input is shown with its source label. Missing values are marked as not provided and were not invented.", S["small"]),
    ]

    # 3. Breakdown
    breakdown_rows = [[_p("Contributor", S["cell_bold"]), _p("Sensible (W)", S["cell_bold"]), _p("Latent (W)", S["cell_bold"]), _p("Total (W)", S["cell_bold"])]]
    for item in calculation.get("component_breakdown", []):
        breakdown_rows.append([
            _p(item.get("label", item.get("key", "")), S["cell"]),
            _p(_fmt(item.get("sensible_w", 0.0)), S["cell"]),
            _p(_fmt(item.get("latent_w", 0.0)), S["cell"]),
            _p(_fmt(item.get("total_w", 0.0)), S["cell_bold"]),
        ])
    story += [
        _p("3. Load breakdown", S["section"]),
        _p(f"Outdoor { _fmt(design.get('outdoor_db_c')) } deg C DB  |  Indoor { _fmt(design.get('indoor_db_c')) } deg C DB  |  Temperature difference { _fmt(design.get('delta_t_k')) } K", S["small"]),
        Spacer(1, 1*mm),
        _data_table(breakdown_rows, [82*mm, 29*mm, 29*mm, 30*mm]),
    ]

    # 4. Total
    sensible_w = calculation.get("sensible_load_w", 0.0)
    latent_w = calculation.get("latent_load_w", 0.0)
    total_w = calculation.get("total_load_w", 0.0)
    story += [
        _p("4. Calculated cooling load", S["section"]),
        _data_table([
            [_p("Load component", S["cell_bold"]), _p("Watts", S["cell_bold"]), _p("Kilowatts", S["cell_bold"]), _p("BTU/h", S["cell_bold"]), _p("TR", S["cell_bold"])],
            [_p("Sensible", S["cell"]), _p(_fmt(sensible_w), S["cell"]), _p(_fmt(conversions.get("sensible_kw")), S["cell"]), _p("—", S["cell"]), _p("—", S["cell"])],
            [_p("Latent", S["cell"]), _p(_fmt(latent_w), S["cell"]), _p(_fmt(conversions.get("latent_kw")), S["cell"]), _p("—", S["cell"]), _p("—", S["cell"])],
            [_p("Total", S["cell_bold"]), _p(_fmt(total_w), S["cell_bold"]), _p(_fmt(conversions.get("total_kw"), 3), S["cell_bold"]), _p(_fmt(conversions.get("total_btu_h"), 1), S["cell_bold"]), _p(_fmt(conversions.get("total_tr"), 3), S["cell_bold"])],
        ], [36*mm, 33*mm, 33*mm, 38*mm, 30*mm]),
        Spacer(1, 1.5*mm),
        _p("Conversion basis: 1 TR = 12,000 BTU/h = 3.517 kW. Totals are calculated values, not equipment catalog ratings.", S["small"]),
    ]

    # 5. Capacity
    cap_rows = []
    if capacity.get("recommended"):
        rng = capacity.get("capacity_range_kw") or {}
        cap_rows = [
            [_p("Recommended range", S["cell_bold"]), _p(f"{_fmt(rng.get('min'))} to {_fmt(rng.get('max'))} kW", S["cell"])],
            [_p("Selected nominal capacity", S["cell_bold"]), _p(f"{_fmt(capacity.get('selected_capacity_tr'), 1)} TR ({_fmt(capacity.get('selected_capacity_kw'))} kW)", S["cell"])],
            [_p("Difference from load", S["cell_bold"]), _p(f"{_fmt(capacity.get('difference_kw'))} kW ({_fmt(capacity.get('difference_pct'), 1)}%)", S["cell"])],
            [_p("Flags", S["cell_bold"]), _p(", ".join(capacity.get("flags") or ["None"]), S["cell"])],
        ]
    story += [_p("5. Capacity guidance", S["section"]), _p(capacity.get("explanation") or capacity.get("reason") or "No guidance available.", S["body"])]
    if cap_rows:
        story.append(Spacer(1, 1*mm))
        story.append(_kv_table(cap_rows, [55*mm, 115*mm]))

    # 6. Recommendations
    rec_rows = [[_p("Priority", S["cell_bold"]), _p("Contributor", S["cell_bold"]), _p("Recommendation", S["cell_bold"])]]
    for rec in recommendations:
        rec_rows.append([_p(str(rec.get("priority","")), S["cell"]), _p(rec.get("contributor_label",""), S["cell_bold"]), _p(rec.get("description",""), S["cell"])])
    if len(rec_rows) == 1:
        rec_rows.append([_p("—", S["cell"]), _p("No recommendations", S["cell"]), _p("No recommendation data was available.", S["cell"])])
    story += [
        _p("6. Energy-efficiency recommendations", S["section"]),
        _data_table(rec_rows, [18*mm, 46*mm, 106*mm], header_bg=colors.HexColor("#2B3A36")),
        Spacer(1, 1.5*mm),
        _p("Recommendations are ranked by calculated contribution. No exact energy or cost savings are claimed.", S["small"]),
    ]

    # 7. Limitations
    limitations = list(calculation.get("method_limits") or [])
    limitations += [
        "Preliminary decision-support tool only. Not a substitute for a qualified mechanical engineer, certified HVAC design, or a full professional load calculation.",
        "Material properties, solar values, and design conditions may include demonstration assumptions pending engineering review.",
        "AI-generated explanations do not alter deterministic calculation results.",
    ]
    lim_rows = [[_p("No.", S["cell_bold"]), _p("Limitation / note", S["cell_bold"])]]
    for i, text in enumerate(limitations, 1):
        lim_rows.append([_p(str(i), S["cell"]), _p(text, S["cell"])])
    story += [_p("7. Limitations and disclaimer", S["section"]), _data_table(lim_rows, [14*mm, 156*mm], header_bg=colors.HexColor("#3F474A"))]

    assumptions = calculation.get("assumptions") or []
    if assumptions:
        story += [Spacer(1, 2*mm), _p("Assumptions recorded with this calculation", S["section"])]
        for a in assumptions:
            story.append(_p(f"• {a}", S["small"]))

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=16*mm, rightMargin=16*mm, topMargin=14*mm, bottomMargin=16*mm,
                            title="HVACision AI Preliminary Assessment", author="HVACision AI")
    def _footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.6)
        canvas.line(16*mm, 12*mm, A4[0]-16*mm, 12*mm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(16*mm, 8.5*mm, "HVACision AI  |  Preliminary cooling-load assessment")
        canvas.drawCentredString(A4[0]/2, 8.5*mm, "Not a certified HVAC design")
        canvas.drawRightString(A4[0]-16*mm, 8.5*mm, f"Page {document.page}")
        canvas.restoreState()
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
