"""PDF assessment report generation.

All numbers are taken from the saved calculation record so the PDF and the
dashboard cannot disagree (PRD AC-07.2).
"""

from __future__ import annotations

from html import escape
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

DARK = colors.HexColor("#0F2B33")
ACCENT = colors.HexColor("#0E7C86")
LIGHT = colors.HexColor("#EAF3F4")
MUTED = colors.HexColor("#5A6B70")

SOURCE_LABELS = {
    "user-provided": "user-provided",
    "measured": "measured",
    "reference dataset": "reference dataset",
    "assumed": "assumed",
}


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)), style)


def _fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "not provided"
    if isinstance(value, float):
        return f"{value:,.{digits}f}"
    return str(value)


def _table(data: list[list[Any]], widths: list[float], styles: ParagraphStyle) -> Table:
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), DARK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D6D8")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def _label_friendly(key: str) -> str:
    return key.replace("_", " ").strip().title()


def generate_report_pdf(assessment: dict[str, Any]) -> bytes:
    """Build the seven-section PDF report from a saved assessment record."""
    project = assessment.get("project") or {}
    room = assessment.get("room") or {}
    calculation = assessment.get("calculation") or {}
    inputs = assessment.get("input_snapshot") or calculation.get("input_snapshot") or {}
    sources = inputs.get("input_sources") or {}
    capacity = assessment.get("capacity") or {}
    recommendations = assessment.get("recommendations") or []

    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "HVBody", parent=styles["BodyText"], fontSize=9, leading=13, alignment=TA_LEFT,
        textColor=DARK,
    )
    small = ParagraphStyle("HVSmall", parent=body, fontSize=7.5, leading=10, textColor=MUTED)
    cell = ParagraphStyle("HVCell", parent=body, fontSize=8, leading=11)
    h1 = ParagraphStyle(
        "HVH1", parent=styles["Heading1"], fontSize=20, leading=24, textColor=DARK, spaceAfter=4
    )
    h2 = ParagraphStyle(
        "HVH2", parent=styles["Heading2"], fontSize=12, leading=15, textColor=ACCENT,
        spaceBefore=10, spaceAfter=5,
    )

    story: list[Any] = [
        _p("HVACision AI - Preliminary Cooling-Load Assessment", h1),
        _p("Explainable decision support for a single room. Not a certified engineering design.", small),
        Spacer(1, 6 * mm),
    ]

    # 1. Project and room details
    story += [
        _p("1. Project and room details", h2),
        _table(
            [
                [_p("Field", styles["Normal"]), _p("Value", styles["Normal"])],
                [_p("Project", cell), _p(project.get("project_name", "Unknown"), cell)],
                [_p("Building type", cell), _p(project.get("building_type", "Unknown"), cell)],
                [_p("Location", cell), _p(project.get("location", "Unknown"), cell)],
                [_p("Room", cell), _p(room.get("room_name", "Unknown"), cell)],
                [_p("Floor level", cell), _p(inputs.get("floor_level") or "not provided", cell)],
                [_p("Created", cell), _p(project.get("created_at") or assessment.get("created_at") or "not provided", cell)],
            ],
            [45 * mm, 125 * mm],
            cell,
        ),
    ]

    # 2. Inputs, units, environmental conditions and source labels
    input_rows = [[_p("Input", styles["Normal"]), _p("Value", styles["Normal"]), _p("Source", styles["Normal"])]]
    input_fields = [
        ("length_m", "m"), ("width_m", "m"), ("height_m", "m"),
        ("floor_area_m2", "m2 (calculated)"), ("volume_m3", "m3 (calculated)"),
        ("wall_type", "selection"), ("roof_type", "selection"),
        ("window_area_m2", "m2"), ("orientation", "direction"),
        ("glazing_type", "selection"), ("shading_type", "selection"),
        ("occupants", "persons"), ("lighting_w", "W"), ("equipment_w", "W"),
        ("indoor_db_c", "deg C"), ("indoor_rh_pct", "% RH"),
        ("outdoor_db_c", "deg C"), ("outdoor_wb_c", "deg C"),
        ("outdoor_rh_pct", "% RH"),
        ("ventilation_lps_per_person", "L/s per person"),
        ("infiltration_ach", "air changes / hour"),
    ]
    geometry = calculation.get("geometry") or {}
    for key, unit in input_fields:
        value = geometry.get(key, inputs.get(key))
        if key == "floor_area_m2" or key == "volume_m3":
            source = "calculated"
        else:
            source = SOURCE_LABELS.get(str(sources.get(key, "assumed")), "assumed")
        input_rows.append(
            [_p(_label_friendly(key), cell), _p(f"{_fmt(value)} {unit}", cell), _p(source, cell)]
        )
    story += [
        _p("2. Inputs, units, environmental conditions and assumptions", h2),
        _table(input_rows, [62 * mm, 68 * mm, 40 * mm], cell),
        _p("Every value carries one source label. Missing humidity values are shown as not provided and are never silently filled in.", small),
    ]

    # 3. Calculation method and cooling-load breakdown
    breakdown_rows = [
        [
            _p("Contributor", styles["Normal"]),
            _p("Sensible (W)", styles["Normal"]),
            _p("Latent (W)", styles["Normal"]),
            _p("Total (W)", styles["Normal"]),
        ]
    ]
    for item in calculation.get("component_breakdown", []):
        breakdown_rows.append(
            [
                _p(item.get("label", item.get("key", "")), cell),
                _p(_fmt(item.get("sensible_w", 0.0)), cell),
                _p(_fmt(item.get("latent_w", 0.0)), cell),
                _p(_fmt(item.get("total_w", 0.0)), cell),
            ]
        )
    design = calculation.get("design_conditions") or {}
    story += [
        PageBreak(),
        _p("3. Calculation method and cooling-load breakdown", h2),
        _p(
            f"Aggregation method: {calculation.get('method_id', 'SS-TOTAL-SENSIBLE-LATENT-v1')}. "
            f"Outdoor dry-bulb {_fmt(design.get('outdoor_db_c'))} deg C; indoor design "
            f"{_fmt(design.get('indoor_db_c'))} deg C; design difference "
            f"{_fmt(design.get('delta_t_k'))} K.",
            body,
        ),
        _table(breakdown_rows, [80 * mm, 30 * mm, 30 * mm, 30 * mm], cell),
    ]

    # 4. Sensible, latent and total load
    conversions = calculation.get("conversions") or {}
    sensible_w = calculation.get("sensible_load_w", 0.0)
    latent_w = calculation.get("latent_load_w", 0.0)
    total_w = calculation.get("total_load_w", 0.0)
    story += [
        _p("4. Estimated cooling load", h2),
        _table(
            [
                [_p("Load", styles["Normal"]), _p("W", styles["Normal"]), _p("kW", styles["Normal"]),
                 _p("BTU/h", styles["Normal"]), _p("TR", styles["Normal"])],
                [_p("Sensible", cell), _p(_fmt(sensible_w), cell), _p(_fmt(conversions.get("sensible_kw")), cell),
                 _p("-", cell), _p("-", cell)],
                [_p("Latent", cell), _p(_fmt(latent_w), cell), _p(_fmt(conversions.get("latent_kw")), cell),
                 _p("-", cell), _p("-", cell)],
                [_p("Total", cell), _p(_fmt(total_w), cell), _p(_fmt(conversions.get("total_kw"), 3), cell),
                 _p(_fmt(conversions.get("total_btu_h"), 1), cell), _p(_fmt(conversions.get("total_tr"), 3), cell)],
            ],
            [34 * mm, 34 * mm, 34 * mm, 40 * mm, 28 * mm],
            cell,
        ),
        _p("Total load equals sensible load plus latent load. Conversion basis: 1 TR = 12,000 BTU/h = 3.517 kW.", small),
    ]

    # 5. AC capacity guidance and explanation
    story += [
        _p("5. AC capacity guidance", h2),
        _p(capacity.get("explanation") or capacity.get("reason") or "No guidance available.", body),
    ]
    if capacity.get("recommended"):
        rng = capacity.get("capacity_range_kw") or {}
        flags = capacity.get("flags") or []
        story += [
            _p(
                f"Recommended range: {_fmt(rng.get('min'))} - {_fmt(rng.get('max'))} kW. "
                f"Selected nominal: {_fmt(capacity.get('selected_capacity_tr'), 1)} TR "
                f"({_fmt(capacity.get('selected_capacity_kw'))} kW). "
                f"Difference from calculated load: {_fmt(capacity.get('difference_kw'))} kW "
                f"({_fmt(capacity.get('difference_pct'), 1)}%).",
                body,
            ),
            _p(
                "Flags: " + (", ".join(flags) if flags else "none") + ".",
                small,
            ),
        ]

    # 6. Energy-efficiency recommendations
    rec_rows = [
        [_p("Priority", styles["Normal"]), _p("Contributor addressed", styles["Normal"]),
         _p("Recommendation", styles["Normal"])]
    ]
    for rec in recommendations:
        rec_rows.append(
            [
                _p(rec.get("priority", ""), cell),
                _p(rec.get("contributor_label", ""), cell),
                _p(rec.get("description", ""), cell),
            ]
        )
    story += [
        _p("6. Energy-efficiency recommendations", h2),
        _table(rec_rows, [18 * mm, 52 * mm, 100 * mm], cell),
        _p("Recommendations are ranked by contribution to the calculated load. No exact energy or cost saving is claimed.", small),
    ]

    # 7. Limitations and disclaimer
    limitations = list(calculation.get("method_limits") or [])
    limitations += [
        "Preliminary decision-support tool only. It does not replace a qualified mechanical "
        "engineer, certified HVAC design or a complete professional load calculation.",
        "Material properties, solar values and design conditions used here are demonstration "
        "assumptions pending engineering review and must not be used as verified design values.",
        "AI-generated explanations never change the deterministic numbers in this report.",
    ]
    limitation_rows = [[_p("#", styles["Normal"]), _p("Limitation", styles["Normal"])]]
    for index, text in enumerate(limitations, start=1):
        limitation_rows.append([_p(index, cell), _p(text, cell)])
    story += [
        _p("7. Limitations and preliminary-use disclaimer", h2),
        _table(limitation_rows, [12 * mm, 158 * mm], cell),
        Spacer(1, 4 * mm),
        KeepTogether(
            [
                _p("Assumptions recorded with this calculation", h2),
                *[_p(f"- {item}", small) for item in (calculation.get("assumptions") or [])],
            ]
        ),
    ]

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title="HVACision AI Preliminary Assessment",
        author="HVACision AI",
    )

    def _footer(canvas, document):  # pragma: no cover - reportlab callback
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(16 * mm, 9 * mm, "HVACision AI - preliminary assessment, not certified design")
        canvas.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
