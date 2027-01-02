from io import BytesIO
from xml.sax.saxutils import escape

from django.http import HttpResponse

# Excel
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# PDF
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    LongTable,
    TableStyle,
    Paragraph,
    Spacer,
)


# ==========================================
# EXCEL EXPORT
# ==========================================

def export_excel(filename, title, headers, rows):

    workbook = Workbook()

    sheet = workbook.active
    sheet.title = title[:31]

    sheet.append(headers)

    # Header styles
    for cell in sheet[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="172B4D"
        )

        cell.alignment = Alignment(
            horizontal="center"
        )

    # Report data
    for row in rows:

        sheet.append(row)

        for cell in sheet[sheet.max_row]:

            if isinstance(cell.value, str):
                cell.data_type = "s"

    # Column width
    for column in sheet.columns:

        max_length = 0

        column_letter = get_column_letter(
            column[0].column
        )

        for cell in column:

            if cell.value is not None:

                max_length = max(
                    max_length,
                    len(str(cell.value))
                )

        sheet.column_dimensions[column_letter].width = min(
            max(max_length + 4, 12),
            45
        )

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        )
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}.xlsx"'
    )

    workbook.save(response)

    return response


# ==========================================
# PDF EXPORT
# ==========================================

def export_pdf(filename, title, headers, rows):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=24,
        rightMargin=24,
        topMargin=24,
        bottomMargin=24
    )

    styles = getSampleStyleSheet()

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=12
    )

    header_style = ParagraphStyle(
        "ReportHeader",
        parent=body_style,
        fontName="Helvetica-Bold",
        textColor=colors.white
    )

    elements = [

        Paragraph(
            "Maintenance Manager - Power &amp; AC",
            styles["Title"]
        ),

        Spacer(1, 10),

        Paragraph(
            escape(title),
            styles["Heading2"]
        ),

        Spacer(1, 12),
    ]

    data = [[
        Paragraph(escape(str(header)), header_style)
        for header in headers
    ]]

    for row in rows:

        data.append([
            Paragraph(
                escape(str(value) if value is not None else "-"),
                body_style
            )
            for value in row
        ])

    if len(data) == 1:

        data.append([
            Paragraph("No records found.", body_style)
        ] + [""] * (len(headers) - 1))

    table = LongTable(
        data,
        colWidths=[document.width / len(headers)] * len(headers),
        repeatRows=1,
        splitInRow=1
    )

    table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#172B4D")),

        ("GRID", (0, 0), (-1, -1),
         0.4, colors.lightgrey),

        ("VALIGN", (0, 0), (-1, -1), "TOP"),

        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F4F6F9")]),

        ("TOPPADDING", (0, 0), (-1, -1), 8),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    elements.append(table)

    document.build(elements)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}.pdf"'
    )

    buffer.close()

    return response


#----------------------------------------------------------------------------------

def export_report(report_type, file_format, records):

    # ======================================
    # MAINTENANCE REPORT
    # ======================================

    if report_type == "maintenance":

        title = "Maintenance Report"

        headers = [
            "Equipment ID",
            "Site",
            "Task",
            "Due Date",
            "Completed Date",
            "Technician",
            "Status",
            "Remarks"
        ]

        rows = (
            [
                r.schedule.equipment.equipment_id,
                r.schedule.equipment.site.name,
                r.schedule.get_task_type_display(),
                r.due_date,
                r.completed_date,
                r.technician.username,
                r.result,
                r.remarks
            ]
            for r in records.iterator()
        )

    # ======================================
    # DIESEL REPORT
    # ======================================

    elif report_type == "diesel":

        title = "Diesel Report"

        headers = [
            "Generator",
            "Site",
            "Filled Date",
            "Litres Filled",
            "Tank Level (L)",
            "Running Hours",
            "Recorded By",
            "Remarks"
        ]

        rows = (
            [
                r.equipment.equipment_id,
                r.equipment.site.name,
                r.filled_date,
                r.litres,
                r.tank_level_after,
                r.running_hours,
                r.recorded_by.username,
                r.remarks
            ]
            for r in records.iterator()
        )

    # ======================================
    # EQUIPMENT REPORT
    # ======================================

    elif report_type == "equipment":

        title = "Equipment Report"

        headers = [
            "Equipment ID",
            "Name",
            "Type",
            "Site",
            "Make",
            "Status"
        ]

        rows = (
            [
                r.equipment_id,
                r.name,
                r.get_equipment_type_display(),
                r.site.name,
                r.make,
                "Active" if r.active else "Inactive"
            ]
            for r in records.iterator()
        )

    # ======================================
    # DAILY READINGS REPORT
    # ======================================

    elif report_type == "daily_readings":

        title = "Daily Readings Report"

        headers = [
            "Generator",
            "Site",
            "Date",
            "Running Hours",
            "Water Check",
            "Oil Check",
            "Battery Voltage (V)",
            "Recorded By",
            "Remarks"
        ]

        rows = (
            [
                r.equipment.equipment_id,
                r.equipment.site.name,
                r.reading_date,
                r.running_hours,

                "Checked" if r.water_level_checked
                else "Not Checked",

                "Checked" if r.oil_level_checked
                else "Not Checked",

                r.battery_voltage,
                r.recorded_by.username,
                r.remarks
            ]
            for r in records.iterator()
        )

    else:

        raise ValueError("Invalid report type")

    # Select export format
    filename = title.replace(" ", "_")

    if file_format == "excel":

        return export_excel(
            filename, title, headers, rows
        )

    if file_format == "pdf":

        return export_pdf(
            filename, title, headers, rows
        )

    raise ValueError("Invalid export format")