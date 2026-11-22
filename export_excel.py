"""Writes the results to an Excel file (can also be imported into Google Sheets)."""

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER = ["Rank", "Score /100", "Site", "Title", "Price (€)", "Width (cm)",
          "Rating /5", "Reviews", "Seller", "Location", "Contact", "Link"]
WIDTHS = [6, 10, 11, 55, 10, 12, 8, 8, 18, 16, 40, 50]
GREEN = PatternFill("solid", fgColor="D9EAD3")
GREY = PatternFill("solid", fgColor="EFEFEF")


def export(results: dict, drafts: list[dict], path: str):
    """results = {item_name: [ranked offers]}"""
    workbook = Workbook()
    workbook.remove(workbook.active)

    for item_name, offers in results.items():
        sheet = workbook.create_sheet(item_name[:31])  # Excel limits names to 31 characters
        _header(sheet, HEADER, WIDTHS)
        for rank, o in enumerate(offers, start=1):
            sheet.append([rank, o.score, o.site, o.title, o.price, o.width_cm,
                          o.rating, o.review_count, o.seller, o.location, o.contact, o.link])
            row = sheet.max_row
            link = sheet.cell(row, len(HEADER))
            if o.link:
                link.hyperlink = o.link
                link.font = Font(color="1155CC", underline="single")
            if rank <= 3 and o.score > 0:
                for col in range(1, len(HEADER) + 1):
                    sheet.cell(row, col).fill = GREEN
        sheet.auto_filter.ref = sheet.dimensions

    sheet = workbook.create_sheet("Leboncoin messages")
    _header(sheet, ["Item", "Offer", "Link", "Message", "Sent?"], [18, 40, 50, 70, 10])
    for d in drafts:
        sheet.append([d["item"], d["offer"], d["link"], d["message"], "No"])
        for col in range(1, 6):
            sheet.cell(sheet.max_row, col).alignment = Alignment(wrap_text=True, vertical="top")

    workbook.save(path)


def _header(sheet, titles, widths):
    sheet.append(titles)
    for col, width in enumerate(widths, start=1):
        cell = sheet.cell(1, col)
        cell.font = Font(bold=True)
        cell.fill = GREY
        sheet.column_dimensions[get_column_letter(col)].width = width
    sheet.freeze_panes = "A2"
