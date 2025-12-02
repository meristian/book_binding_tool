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


def create_booklets(pdf_bytes: bytes, sheets_per_booklet: int) -> list[bytes]:
    """
    Split a PDF into multiple booklets, each with a fixed number of sheets.

    Args:
        pdf_bytes: Raw bytes of the input PDF.
        sheets_per_booklet: Number of sheets per booklet (each sheet = 4 pages).

    Returns:
        List of imposed booklet PDFs as bytes.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    pages_per_booklet = sheets_per_booklet * 4

    booklets = []
    for start in range(0, total_pages, pages_per_booklet):
        end = min(start + pages_per_booklet, total_pages)
        chunk_pages = end - start

        padded_total = _calculate_padded_page_count(chunk_pages)
        pages = _build_page_list_from_range(reader, start, end, padded_total)
        imposed_order = _calculate_imposition_order(padded_total)

        booklet_bytes = _write_imposed_pdf(pages, imposed_order)
        booklets.append(booklet_bytes)

    return booklets


def extract_sheet(booklet_pdf_bytes: bytes, sheet_num: int = 1) -> bytes:
    """
    Extract a specific sheet (4 imposed pages) for test printing.

    Args:
        booklet_pdf_bytes: Bytes of an already-imposed booklet PDF.
        sheet_num: 1-based sheet number to extract.

    Returns:
        Bytes of a PDF containing only the specified sheet (up to 4 pages).
    """
    reader = PdfReader(io.BytesIO(booklet_pdf_bytes))
    writer = PdfWriter()

    start_idx = (sheet_num - 1) * 4
    end_idx = min(start_idx + 4, len(reader.pages))

    for i in range(start_idx, end_idx):
        writer.add_page(reader.pages[i])

    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def get_sheet_page_numbers(padded_total: int, sheet_num: int) -> tuple[int, int, int, int]:
    """
    Get the original page numbers that appear on a specific sheet.

    Args:
        padded_total: Total pages after padding (must be divisible by 4).
        sheet_num: 1-based sheet number.

    Returns:
        Tuple of (front_left, front_right, back_left, back_right) page numbers (1-indexed).
    """
    # Calculate the imposition order for this sheet
    # Sheet 1: left=0, right=padded_total-1
    # Sheet 2: left=2, right=padded_total-3
    # Sheet N: left=2*(N-1), right=padded_total-1-2*(N-1)
    offset = (sheet_num - 1) * 2
    left = offset
    right = padded_total - 1 - offset

    # Convert to 1-indexed page numbers
    front_left = right + 1      # Last of remaining
    front_right = left + 1      # First of remaining
    back_left = left + 2        # Second of remaining
    back_right = right          # Second-to-last of remaining

    return (front_left, front_right, back_left, back_right)


def get_booklet_info(pdf_bytes: bytes, sheets_per_booklet: int | None = None) -> dict:
    """
    Get information about how the PDF will be converted to booklet(s).

    Args:
        pdf_bytes: Raw bytes of the input PDF.
        sheets_per_booklet: If provided, splits into multiple booklets.

    Returns:
        Dictionary with total_pages, num_booklets, and per-booklet info.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)

    if sheets_per_booklet is None:
        # Single booklet mode
        padded_total = _calculate_padded_page_count(total_pages)
        blanks_added = padded_total - total_pages
        num_sheets = padded_total // 4

        return {
            "total_pages": total_pages,
            "num_booklets": 1,
            "sheets_per_booklet": num_sheets,
            "booklets": [
                {
                    "booklet_num": 1,
                    "start_page": 1,
                    "end_page": total_pages,
                    "pages_in_booklet": total_pages,
                    "blanks_added": blanks_added,
                    "padded_total": padded_total,
                    "num_sheets": num_sheets,
                }
            ],
        }

    # Multi-booklet mode
    pages_per_booklet = sheets_per_booklet * 4
    num_booklets = (total_pages + pages_per_booklet - 1) // pages_per_booklet

    booklets_info = []
    for i in range(num_booklets):
        start = i * pages_per_booklet
        end = min(start + pages_per_booklet, total_pages)
        chunk_pages = end - start

        padded_total = _calculate_padded_page_count(chunk_pages)
        blanks_added = padded_total - chunk_pages
        num_sheets = padded_total // 4

        booklets_info.append(
            {
                "booklet_num": i + 1,
                "start_page": start + 1,  # 1-indexed
                "end_page": end,
                "pages_in_booklet": chunk_pages,
                "blanks_added": blanks_added,
                "padded_total": padded_total,
                "num_sheets": num_sheets,
            }
        )

    return {
        "total_pages": total_pages,
        "num_booklets": num_booklets,
        "sheets_per_booklet": sheets_per_booklet,
        "booklets": booklets_info,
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


def _build_page_list_from_range(
    reader: PdfReader, start: int, end: int, padded_total: int
) -> list:
    """Build list of pages from a range, including blank padding pages."""
    pages = [reader.pages[i] for i in range(start, end)]
    chunk_pages = end - start
    pad_count = padded_total - chunk_pages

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
