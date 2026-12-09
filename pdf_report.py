from __future__ import annotations

from datetime import date
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.platypus import HRFlowable, Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils import format_date, money

COMPANY = "EMPLOYEE ZONE"
SUBTITLE = "Workforce Records Report"
PRIMARY = colors.HexColor("#0F766E")
PRIMARY_DARK = colors.HexColor("#115E59")
HIGHLIGHT = colors.HexColor("#F0FDFA")
BORDER = colors.HexColor("#E2E8F0")
INK = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#64748B")
LOGO_PATH = Path(__file__).resolve().parent / "static" / "employee_zone_logo.png"

def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("Title", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=PRIMARY_DARK),
        "sub": ParagraphStyle("Sub", parent=base["Normal"], fontName="Helvetica", fontSize=8.5, leading=11, textColor=MUTED),
        "meta": ParagraphStyle("Meta", parent=base["Normal"], fontName="Helvetica", fontSize=8, leading=10, textColor=MUTED, alignment=2),
        "section": ParagraphStyle("Section", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=PRIMARY),
        "th": ParagraphStyle("TH", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=PRIMARY_DARK),
        "td": ParagraphStyle("TD", parent=base["Normal"], fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=INK),
        "td_small": ParagraphStyle("TDS", parent=base["Normal"], fontName="Helvetica", fontSize=7, leading=9, textColor=INK),
    }

def _header(styles, report_scope: str, count: int):
    left = [
        Paragraph(escape(COMPANY), styles["title"]),
        Spacer(1, 1.5 * mm),
        Paragraph(escape(SUBTITLE), styles["sub"]),
    ]
    right = Paragraph(
        f"Scope: {escape(report_scope)}<br/>Records: {count}<br/>Generated: {escape(format_date(date.today()))}",
        styles["meta"],
    )
    table = Table([[left, right]], colWidths=[180 * mm, 80 * mm])
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return table

def _summary(styles, rows: list[dict]):
    total = len(rows)
    active = sum(1 for r in rows if (r.get("status") or "") == "Active")
    inactive = sum(1 for r in rows if (r.get("status") or "") == "Inactive")
    depts = len({(r.get("department") or "").strip() for r in rows if (r.get("department") or "").strip()})
    data = [[
        Paragraph(f"<font size=7 color='#64748B'>TOTAL EMPLOYEES</font><br/><b><font color='#0F766E'>{total}</font></b>", styles["section"]),
        Paragraph(f"<font size=7 color='#64748B'>ACTIVE</font><br/><b><font color='#1E293B'>{active}</font></b>", styles["section"]),
        Paragraph(f"<font size=7 color='#64748B'>INACTIVE</font><br/><b><font color='#1E293B'>{inactive}</font></b>", styles["section"]),
        Paragraph(f"<font size=7 color='#64748B'>DEPARTMENTS</font><br/><b><font color='#1E293B'>{depts}</font></b>", styles["section"]),
    ]]
    t = Table(data, colWidths=[65 * mm] * 4)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HIGHLIGHT),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t

def build_employee_report_pdf(rows: list[dict], report_scope: str = "All employees") -> bytes:
    styles = _styles()
    data = [[
        Paragraph("ID", styles["th"]),
        Paragraph("Name", styles["th"]),
        Paragraph("Department", styles["th"]),
        Paragraph("Designation", styles["th"]),
        Paragraph("Phone", styles["th"]),
        Paragraph("Email", styles["th"]),
        Paragraph("Join Date", styles["th"]),
        Paragraph("Status", styles["th"]),
        Paragraph("Salary", styles["th"]),
    ]]

    for row in rows:
        data.append([
            Paragraph(escape(str(row.get("employee_id") or "—")), styles["td"]),
            Paragraph(escape(str(row.get("full_name") or "—")), styles["td"]),
            Paragraph(escape(str(row.get("department") or "—")), styles["td"]),
            Paragraph(escape(str(row.get("designation") or "—")), styles["td"]),
            Paragraph(escape(str(row.get("phone") or "—")), styles["td"]),
            Paragraph(escape(str(row.get("email") or "—")), styles["td_small"]),
            Paragraph(escape(format_date(row.get("join_date"))), styles["td"]),
            Paragraph(escape(str(row.get("status") or "—")), styles["td"]),
            Paragraph(escape(money(row.get("salary"))), styles["td"]),
        ])

    if len(data) == 1:
        data.append([Paragraph("No employee records found for the selected filters.", styles["td"])] + [""] * 8)

    table = Table(
        data,
        colWidths=[18*mm, 34*mm, 30*mm, 30*mm, 24*mm, 48*mm, 22*mm, 20*mm, 28*mm],
        repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HIGHLIGHT),
        ("TEXTCOLOR", (0, 0), (-1, 0), PRIMARY_DARK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FBFDFD")]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, PRIMARY),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (6, 1), (8, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))

    story = [
        _header(styles, report_scope, len(rows)),
        Spacer(1, 4 * mm),
        HRFlowable(width="100%", thickness=0.8, color=PRIMARY, spaceBefore=0, spaceAfter=4 * mm),
        Paragraph("SUMMARY", styles["section"]),
        Spacer(1, 2 * mm),
        _summary(styles, rows),
        Spacer(1, 5 * mm),
        Paragraph("EMPLOYEE RECORDS", styles["section"]),
        Spacer(1, 2 * mm),
        table,
        Spacer(1, 4 * mm),
        Paragraph(escape("This is a system-generated report based on the records currently stored in the application."), styles["sub"]),
    ]

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=10 * mm,
        rightMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title="Employee Zone Report",
        author=COMPANY,
    )
    doc.build(story)
    return buf.getvalue()

def _v(value, fallback="N/A", max_len=None):
    if value is None:
        return fallback
    if isinstance(value, str):
        v = " ".join(value.split()).strip()
    else:
        v = str(value).strip()
    if not v:
        return fallback
    if max_len and len(v) > max_len:
        v = v[: max_len - 1].rstrip() + "…"
    return v

def _money_or_na(value):
    if value is None or value == "":
        return "N/A"
    try:
        if isinstance(value, str) and not value.strip():
            return "N/A"
        return money(float(value))
    except Exception:
        return "N/A"

def _section_title(text, styles):
    return Paragraph(f"<font color='#0F766E'><b>{escape(text)}</b></font>", styles["sec"])

def _kv_table(rows, styles, col_widths):
    data = []
    for label, value in rows:
        data.append([
            Paragraph(f"<b>{escape(label)}</b>", styles["label"]),
            Paragraph(escape(_v(value)), styles["value"]),
        ])
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FCFB")),
        ("BACKGROUND", (1, 0), (1, -1), colors.white),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t

def build_individual_employee_pdf(employee: dict) -> bytes:
    """Build a one-page A4 portrait profile report for a single selected employee."""
    emp = dict(employee or {})
    base = getSampleStyleSheet()
    styles = {
        "brand": ParagraphStyle("brand", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=13, leading=15, textColor=PRIMARY_DARK),
        "brandSub": ParagraphStyle("brandSub", parent=base["Normal"], fontName="Helvetica", fontSize=7, leading=8.5, textColor=MUTED),
        "reportTitle": ParagraphStyle("reportTitle", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=13, leading=15, textColor=PRIMARY, alignment=1, spaceBefore=0, spaceAfter=1),
        "reportSub": ParagraphStyle("reportSub", parent=base["Normal"], fontName="Helvetica", fontSize=7.5, leading=9, textColor=MUTED, alignment=1),
        "sec": ParagraphStyle("sec", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.2, leading=10, textColor=PRIMARY),
        "label": ParagraphStyle("label", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.2, leading=8.8, textColor=colors.HexColor("#475569")),
        "value": ParagraphStyle("value", parent=base["Normal"], fontName="Helvetica", fontSize=7.4, leading=9, textColor=INK),
        "footer": ParagraphStyle("footer", parent=base["Normal"], fontName="Helvetica", fontSize=6.6, leading=8, textColor=MUTED),
        "conf": ParagraphStyle("conf", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=6.8, leading=8.2, textColor=PRIMARY_DARK, alignment=1),
    }

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=10 * mm,
        bottomMargin=9 * mm,
        title="Employee Profile Report",
        author=COMPANY,
    )

    if LOGO_PATH.exists():
        try:
            logo = Image(str(LOGO_PATH))
            logo.drawHeight = 16 * mm
            logo.drawWidth = 16 * mm
            logo_cell = logo
        except Exception:
            logo_cell = Paragraph("<font color='#0F766E'><b>EZ</b></font>", styles["brand"])
    else:
        logo_cell = Paragraph("<font color='#0F766E'><b>EZ</b></font>", styles["brand"])

    brand_block = [
        Paragraph(escape(COMPANY), styles["brand"]),
        Paragraph("Human Resource Management", styles["brandSub"]),
    ]
    meta_right = Paragraph(
        f"<font color='#64748B'>Generated: {escape(format_date(date.today()))}</font>",
        ParagraphStyle("metaR", parent=styles["brandSub"], alignment=2, leading=8.5),
    )
    header = Table([[logo_cell, brand_block, meta_right]], colWidths=[20 * mm, 112 * mm, 50 * mm])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, 0), "LEFT"),
        ("ALIGN", (2, 0), (2, 0), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))

    full_width = 182 * mm
    label_w = 46 * mm
    value_w = full_width - label_w

    story = [header]
    story.append(HRFlowable(width="100%", thickness=0.9, color=PRIMARY, spaceBefore=2, spaceAfter=4))
    story.append(Paragraph("EMPLOYEE PROFILE REPORT", styles["reportTitle"]))
    story.append(Paragraph("Official Employee Record", styles["reportSub"]))
    story.append(Spacer(1, 3.5 * mm))

    story.append(_section_title("Employee Information", styles))
    story.append(Spacer(1, 1.2 * mm))
    story.append(_kv_table([
        ("Employee ID", _v(emp.get("employee_id"), max_len=40)),
        ("Employee Name", _v(emp.get("full_name"), max_len=70)),
        ("Department", _v(emp.get("department"), max_len=50)),
        ("Designation", _v(emp.get("designation"), max_len=60)),
        ("Employment Status", _v(emp.get("status"), max_len=30)),
    ], styles, [label_w, value_w]))
    story.append(Spacer(1, 2.5 * mm))

    story.append(_section_title("Personal Details", styles))
    story.append(Spacer(1, 1.2 * mm))
    story.append(_kv_table([
        ("Email", _v(emp.get("email"), max_len=70)),
        ("Phone", _v(emp.get("phone"), max_len=35)),
        ("Address", _v(emp.get("address"), max_len=140)),
    ], styles, [label_w, value_w]))
    story.append(Spacer(1, 2.5 * mm))

    story.append(_section_title("Employment Details", styles))
    story.append(Spacer(1, 1.2 * mm))
    story.append(_kv_table([
        ("Joining Date", format_date(emp.get("join_date")) if emp.get("join_date") else "N/A"),
        ("Department", _v(emp.get("department"), max_len=50)),
        ("Designation", _v(emp.get("designation"), max_len=60)),
        ("Salary", _money_or_na(emp.get("salary"))),
    ], styles, [label_w, value_w]))
    story.append(Spacer(1, 2.5 * mm))


    doc.build(story)
    return buf.getvalue()
