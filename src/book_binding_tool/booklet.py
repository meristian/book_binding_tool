"""Core booklet imposition logic for saddle-stitch binding."""

import io

from pypdf import PdfReader, PdfWriter


def create_booklet(pdf_bytes: bytes) -> bytes:
    """
    Create a booklet-ready imposed PDF from the input PDF bytes.

    The imposition pattern for each sheet (4 pages):
        Front: [last, first]
        Back:  [second, second-last]

    Args:
        pdf_bytes: Raw bytes of the input PDF.

    Returns:
        Bytes of the imposed booklet PDF.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)

    padded_total = _calculate_padded_page_count(total_pages)
    pages = _build_page_list(reader, total_pages, padded_total)
    imposed_order = _calculate_imposition_order(padded_total)

    return _write_imposed_pdf(pages, imposed_order)


def extract_first_sheet(booklet_pdf_bytes: bytes) -> bytes:
    """
    Extract only the first 4 imposed pages (1 sheet, duplex) for test printing.

    Args:
        booklet_pdf_bytes: Bytes of an already-imposed booklet PDF.

    Returns:
        Bytes of a PDF containing only the first sheet (up to 4 pages).
    """
    reader = PdfReader(io.BytesIO(booklet_pdf_bytes))
    writer = PdfWriter()

    for i in range(min(4, len(reader.pages))):
        writer.add_page(reader.pages[i])

    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def get_booklet_info(pdf_bytes: bytes) -> dict:
    """
    Get information about how the PDF will be converted to a booklet.

    Args:
        pdf_bytes: Raw bytes of the input PDF.

    Returns:
        Dictionary with total_pages, blanks_added, padded_total, and num_sheets.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    padded_total = _calculate_padded_page_count(total_pages)
    blanks_added = padded_total - total_pages
    num_sheets = padded_total // 4

    return {
        "total_pages": total_pages,
        "blanks_added": blanks_added,
        "padded_total": padded_total,
        "num_sheets": num_sheets,
    }


def _calculate_padded_page_count(total_pages: int) -> int:
    """Calculate the total pages after padding to a multiple of 4."""
    padded = total_pages
    while padded % 4 != 0:
        padded += 1
    return padded


def _build_page_list(reader: PdfReader, total_pages: int, padded_total: int) -> list:
    """Build list of pages including blank padding pages."""
    pages = [reader.pages[i] for i in range(total_pages)]
    pad_count = padded_total - total_pages

    if pad_count > 0:
        blank_page = _create_blank_page(pages[0])
        for _ in range(pad_count):
            pages.append(blank_page)

    return pages


def _create_blank_page(template_page):
    """Create a blank page with the same dimensions as the template."""
    blank_writer = PdfWriter()
    blank_writer.add_blank_page(
        width=template_page.mediabox.width, height=template_page.mediabox.height
    )
    blank_buffer = io.BytesIO()
    blank_writer.write(blank_buffer)
    blank_buffer.seek(0)
    blank_reader = PdfReader(blank_buffer)
    return blank_reader.pages[0]


def _calculate_imposition_order(padded_total: int) -> list[int]:
    """
    Calculate the page order for booklet imposition.

    For each sheet of paper (which holds 4 pages when printed duplex):
        Front side: [last_page, first_page]
        Back side:  [second_page, second_to_last_page]
    """
    left = 0
    right = padded_total - 1
    imposed_order = []

    while left < right:
        imposed_order.append(right)  # front-left = last
        imposed_order.append(left)  # front-right = first
        imposed_order.append(left + 1)  # back-left = second
        imposed_order.append(right - 1)  # back-right = second-last

        left += 2
        right -= 2

    return imposed_order


def _write_imposed_pdf(pages: list, imposed_order: list[int]) -> bytes:
    """Write pages in imposed order to a new PDF."""
    writer = PdfWriter()

    for idx in imposed_order:
        writer.add_page(pages[idx])

    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()
