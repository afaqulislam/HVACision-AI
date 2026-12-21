"""PDF assessment report generation.

All numbers are taken from the saved calculation record so the PDF and the
dashboard cannot disagree.
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

INK = colors.HexColor("#181A1B")
INK_SOFT = colors.HexColor("#3F474A")
ACCENT = colors.HexColor("#1F5C4E")
COPPER = colors.HexColor("#C47A2C")
PAPER = colors.HexColor("#F6F5F1")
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
    if value is None:
        return "Not provided"
    if isinstance(value, float):
        if digits == 0:
            return f"{value:,.0f}"
        return f"{value:,.{digits}f}"
    return str(value)


def _fmt_date(value: Any) -> str:
    if not value:
        return "Not recorded"
    raw = str(value)
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        # Show local-like readable timestamp without microseconds noise.
        dt = dt.replace(microsecond=0)
        return dt.strftime("%d %b %Y, %H:%M UTC") if dt.tzinfo else dt.strftime("%d %b %Y, %H:%M")
    except ValueError:
        return raw


def _method_label(method_id: Any) -> str:
    raw = str(method_id or "Not recorded")
    mapping = {
        "SS-TOTAL-SENSIBLE-LATENT-v1": "Steady-State Cooling Load (Sensible + Latent), v1",
    }
    return mapping.get(raw, raw.replace("-", " ").replace("_", " ").title())


def _label_friendly(key: str) -> str:
    return key.replace("_", " ").strip().title()


def _table(data: list[list[Any]], widths: list[float]) -> Table:
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, 0), 0.6, INK),
                ("LINEBELOW", (0, 1), (-1, -2), 0.35, LINE),
                ("LINEBELOW", (0, -1), (-1, -1), 0.35, LINE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PAPER]),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def generate_report_pdf(assessment: dict[str, Any]) -> bytes:
    """Build a professional, traceable PDF report from a saved assessment record."""
    project = assessment.get("project") or {}
    room = assessment.get("room") or {}
    calculation = assessment.get("calculation") or {}
    inputs = assessment.get("input_snapshot") or calculation.get("input_snapshot") or {}
    sources = inputs.get("input_sources") or {}
    capacity = assessment.get("capacity") or {}
    recommendations = assessment.get("recommendations") or []

    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "HVBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=9, leading=14,
        alignment=TA_LEFT, textColor=INK_SOFT, spaceAfter=4,
    )
    small = ParagraphStyle("HVSmall", parent=body, fontSize=8, leading=12, textColor=MUTED, spaceAfter=2)
    cell = ParagraphStyle("HVCell", parent=body, fontSize=8.5, leading=12, textColor=INK_SOFT, spaceAfter=0)
    cell_bold = ParagraphStyle("HVCellBold", parent=cell, fontName="Helvetica-Bold", textColor=INK)
    h1 = ParagraphStyle(
        "HVH1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=24, leading=28,
        textColor=INK, spaceAfter=2, letterSpacing=-0.5,
    )
    h2 = ParagraphStyle(
        "HVH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14,
        textColor=INK, spaceBefore=14, spaceAfter=6, letterSpacing=0.2,
    )
    eyebrow = ParagraphStyle(
        "HVEyebrow", parent=body, fontName="Helvetica-Bold", fontSize=7.5, leading=10,
        textColor=ACCENT, spaceAfter=6, letterSpacing=1.2,
    )
    meta = ParagraphStyle("HVMeta", parent=body, fontSize=8.5, leading=12, textColor=MUTED, spaceAfter=0)
    right_meta = ParagraphStyle("HVMetaR", parent=meta, alignment=TA_RIGHT)

    created_at = _fmt_date(assessment.get("created_at") or project.get("created_at"))
    method_id = calculation.get("method_id") or "Not recorded"

    # Header
    header = Table(
        [[
            [
                _p("HVACISION AI", eyebrow),
                _p("Preliminary Cooling-Load Assessment", h1),
                _p("Traceable decision support for a single-room cooling-load estimate. Not a certified HVAC design.", small),
            ],
            [
                _p(f"Created: {created_at}", right_meta),
                _p(f"Project: {escape(str(project.get('project_name', 'Unknown')))}", right_meta),
                _p(f"Room: {escape(str(room.get('room_name', 'Unknown')))}", right_meta),
                _p(f"Method: {escape(str(method_id))}", right_meta),
            ],
        ]],
        colWidths=[110 * mm, 60 * mm],
    )
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    story: list[Any] = [
        header,
        Spacer(1, 4 * mm),
        Table([[""]], colWidths=[170 * mm], style=TableStyle([("LINEBELOW", (0,0), (-1,-1), 1, LINE)])),
        Spacer(1, 4 * mm),
    ]

    # 1. Project and room details
    story += [
        _p("1. Project and room details", h2),
        _table(
            [
                [_p("Field", cell_bold), _p("Value", cell_bold)],
                [_p("Project name", cell), _p(project.get("project_name", "Unknown"), cell)],
                [_p("Building type", cell), _p(_label_friendly(str(project.get("building_type", "Unknown"))), cell)],
                [_p("Location", cell), _p(project.get("location", "Unknown"), cell)],
                [_p("Room name", cell), _p(room.get("room_name", "Unknown"), cell)],
                [_p("Floor level", cell), _p(inputs.get("floor_level") or "Not provided", cell)],
                [_p("Assessment created", cell), _p(created_at, cell)],
            ],
            [55 * mm, 115 * mm],
        ),
    ]

    # 2. Inputs
    input_rows = [[_p("Input", cell_bold), _p("Value", cell_bold), _p("Source", cell_bold)]]
    input_fields = [
        ("length_m", "m"), ("width_m", "m"), ("height_m", "m"),
        ("floor_area_m2", "m2 (calculated)"), ("volume_m3", "m3 (calculated)"),
        ("wall_type", ""), ("roof_type", ""), ("window_area_m2", "m2"),
        ("orientation", ""), ("glazing_type", ""), ("shading_type", ""),
        ("occupants", "persons"), ("lighting_w", "W"), ("equipment_w", "W"),
        ("indoor_db_c", "deg C"), ("indoor_rh_pct", "% RH"),
        ("outdoor_db_c", "deg C"), ("outdoor_wb_c", "deg C"), ("outdoor_rh_pct", "% RH"),
        ("ventilation_lps_per_person", "L/s per person"), ("infiltration_ach", "ACH"),
    ]
    geometry = calculation.get("geometry") or {}
    for key, unit in input_fields:
        value = geometry.get(key, inputs.get(key))
        if key in ("floor_area_m2", "volume_m3"):
            source = "Calculated"
        else:
            source = SOURCE_LABELS.get(str(sources.get(key, "assumed")), "Assumed")
        value_text = _fmt(value)
        if unit and value is not None:
            value_text = f"{value_text} {unit}"
        elif value is None:
            value_text = "Not provided"
        input_rows.append([_p(_label_friendly(key), cell), _p(value_text, cell), _p(source, cell)])
    story += [
        _p("2. Inputs and source labels", h2),
        _table(input_rows, [68 * mm, 62 * mm, 40 * mm]),
        Spacer(1, 1.5 * mm),
        _p("Every value carries a source label. Missing values are shown as not provided and are never silently filled in.", small),
    ]

    # 3. Method and breakdown
    breakdown_rows = [
        [_p("Contributor", cell_bold), _p("Sensible (W)", cell_bold), _p("Latent (W)", cell_bold), _p("Total (W)", cell_bold)]
    ]
    for item in calculation.get("component_breakdown", []):
        breakdown_rows.append([
            _p(item.get("label", item.get("key", "")), cell),
            _p(_fmt(item.get("sensible_w", 0.0)), cell),
            _p(_fmt(item.get("latent_w", 0.0)), cell),
            _p(_fmt(item.get("total_w", 0.0)), cell_bold),
        ])
    design = calculation.get("design_conditions") or {}
    story += [
        _p("3. Calculation method and load breakdown", h2),
        _p(_method_label(method_id), body),
        _p(
            f"Design conditions: outdoor {_fmt(design.get('outdoor_db_c'))} deg C DB, indoor {_fmt(design.get('indoor_db_c'))} deg C DB, "
            f"temperature difference {_fmt(design.get('delta_t_k'))} K.",
            small,
        ),
        _table(breakdown_rows, [80 * mm, 30 * mm, 30 * mm, 30 * mm]),
    ]

    # 4. Results
    conversions = calculation.get("conversions") or {}
    sensible_w = calculation.get("sensible_load_w", 0.0)
    latent_w = calculation.get("latent_load_w", 0.0)
    total_w = calculation.get("total_load_w", 0.0)
    story += [
        _p("4. Estimated cooling load", h2),
        _table(
            [
                [_p("Load", cell_bold), _p("W", cell_bold), _p("kW", cell_bold), _p("BTU/h", cell_bold), _p("TR", cell_bold)],
                [_p("Sensible", cell), _p(_fmt(sensible_w), cell), _p(_fmt(conversions.get("sensible_kw")), cell), _p("-", cell), _p("-", cell)],
                [_p("Latent", cell), _p(_fmt(latent_w), cell), _p(_fmt(conversions.get("latent_kw")), cell), _p("-", cell), _p("-", cell)],
                [_p("Total", cell_bold), _p(_fmt(total_w), cell_bold), _p(_fmt(conversions.get("total_kw"), 3), cell_bold), _p(_fmt(conversions.get("total_btu_h"), 1), cell_bold), _p(_fmt(conversions.get("total_tr"), 3), cell_bold)],
            ],
            [34 * mm, 34 * mm, 34 * mm, 40 * mm, 28 * mm],
        ),
        Spacer(1, 1.5 * mm),
        _p("Conversion basis: 1 TR = 12,000 BTU/h = 3.517 kW. Totals are calculated values, not equipment catalog ratings.", small),
    ]

    # 5. Capacity
    story += [
        _p("5. AC capacity guidance", h2),
        _p(capacity.get("explanation") or capacity.get("reason") or "No guidance available.", body),
    ]
    if capacity.get("recommended"):
        rng = capacity.get("capacity_range_kw") or {}
        flags = capacity.get("flags") or []
        story += [
            _p(
                f"Recommended range: {_fmt(rng.get('min'))} to {_fmt(rng.get('max'))} kW. "
                f"Selected nominal: {_fmt(capacity.get('selected_capacity_tr'), 1)} TR ({_fmt(capacity.get('selected_capacity_kw'))} kW). "
                f"Difference from calculated load: {_fmt(capacity.get('difference_kw'))} kW ({_fmt(capacity.get('difference_pct'), 1)}%).",
                body,
            ),
            _p("Flags: " + (", ".join(flags) if flags else "None") + ".", small),
        ]

    # 6. Recommendations
    rec_rows = [[_p("Priority", cell_bold), _p("Contributor", cell_bold), _p("Recommendation", cell_bold)]]
    for rec in recommendations:
        rec_rows.append([_p(rec.get("priority", ""), cell), _p(rec.get("contributor_label", ""), cell), _p(rec.get("description", ""), cell)])
    story += [
        _p("6. Energy-efficiency recommendations", h2),
        _table(rec_rows, [18 * mm, 48 * mm, 104 * mm]),
        Spacer(1, 1.5 * mm),
        _p("Recommendations are ranked by contribution to the calculated load. No exact energy or cost savings are claimed.", small),
    ]

    # 7. Limitations
    limitations = list(calculation.get("method_limits") or [])
    limitations += [
        "Preliminary decision-support tool only. It does not replace a qualified mechanical engineer, certified HVAC design, or a complete professional load calculation.",
        "Material properties, solar values, and design conditions may include demonstration assumptions pending engineering review.",
        "AI-generated explanations do not alter deterministic calculation results.",
    ]
    limitation_rows = [[_p("No.", cell_bold), _p("Limitation", cell_bold)]]
    for index, text in enumerate(limitations, start=1):
        limitation_rows.append([_p(str(index), cell), _p(text, cell)])
    story += [
        _p("7. Limitations and disclaimer", h2),
        _table(limitation_rows, [12 * mm, 158 * mm]),
        Spacer(1, 3 * mm),
        KeepTogether([
            _p("Assumptions recorded with this calculation", h2),
            *[_p(f"- {item}", small) for item in (calculation.get("assumptions") or [])],
        ]),
    ]

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm,
        topMargin=14 * mm, bottomMargin=14 * mm,
        title="HVACision AI Preliminary Assessment",
        author="HVACision AI",
    )

    def _footer(canvas, document):  # pragma: no cover
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.5)
        canvas.line(16 * mm, 12 * mm, A4[0] - 16 * mm, 12 * mm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(16 * mm, 8.5 * mm, "HVACision AI  |  Preliminary assessment  |  Not a certified HVAC design")
        canvas.drawRightString(A4[0] - 16 * mm, 8.5 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
