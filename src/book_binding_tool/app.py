"""Streamlit UI for the PDF booklet printer."""

import tempfile

import pypdfium2 as pdfium
import streamlit as st
from PIL import Image

from book_binding_tool.booklet import (
    create_booklet,
    create_booklets,
    extract_sheet,
    get_booklet_info,
    get_sheet_page_numbers,
)
from book_binding_tool.printing import print_pdf

PREVIEW_WIDTH = 150


def render_page_image(pdf_bytes: bytes, page_num: int, total_pages: int) -> Image.Image:
    """
    Render a specific page from PDF bytes as a PIL Image.

    Args:
        pdf_bytes: Raw PDF bytes.
        page_num: 1-based page number to render.
        total_pages: Total pages in the original PDF (for detecting blank pages).

    Returns:
        PIL Image of the rendered page.
    """
    if page_num > total_pages:
        # This is a blank padding page
        pdf = pdfium.PdfDocument(pdf_bytes)
        first_page = pdf[0]
        width, height = first_page.get_size()
        return Image.new("RGB", (int(width), int(height)), color=(255, 255, 255))

    pdf = pdfium.PdfDocument(pdf_bytes)
    page = pdf[page_num - 1]  # 0-indexed
    scale = 2  # Higher scale for better quality
    bitmap = page.render(scale=scale)
    return bitmap.to_pil()


def render_test_sheet_preview(
    pdf_bytes: bytes,
    booklet_info: dict,
    booklet_num: int,
    sheet_num: int,
):
    """Render a visual preview of what the test sheet should look like."""
    booklet = booklet_info["booklets"][booklet_num - 1]
    st.subheader(f"🧾 Booklet {booklet_num}, Sheet {sheet_num} Preview")
    st.caption("Verify this matches your printed test sheet before full printing")

    # Calculate page numbers within this booklet's context
    padded_total = booklet["padded_total"]
    page_offset = booklet["start_page"] - 1  # Convert to 0-indexed offset

    front_left, front_right, back_left, back_right = get_sheet_page_numbers(
        padded_total, sheet_num
    )

    # Adjust to global page numbers
    front_left_global = front_left + page_offset
    front_right_global = front_right + page_offset
    back_left_global = back_left + page_offset
    back_right_global = back_right + page_offset

    total_pages = booklet_info["total_pages"]

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Front side** (faces up first)")
        img_col1, img_col2 = st.columns(2)
        with img_col1:
            img = render_page_image(pdf_bytes, front_left_global, total_pages)
            st.image(img, caption=f"Page {front_left_global}", width=PREVIEW_WIDTH)
        with img_col2:
            img = render_page_image(pdf_bytes, front_right_global, total_pages)
            st.image(img, caption=f"Page {front_right_global}", width=PREVIEW_WIDTH)

    with col2:
        st.markdown("**Back side** (flip along short edge)")
        img_col1, img_col2 = st.columns(2)
        with img_col1:
            img = render_page_image(pdf_bytes, back_left_global, total_pages)
            st.image(img, caption=f"Page {back_left_global}", width=PREVIEW_WIDTH)
        with img_col2:
            img = render_page_image(pdf_bytes, back_right_global, total_pages)
            st.image(img, caption=f"Page {back_right_global}", width=PREVIEW_WIDTH)

    st.info(
        f"**Booklet {booklet_num}, Sheet {sheet_num}:** "
        f"Front-right is page **{front_right_global}**, "
        f"back-left is page **{back_left_global}**."
    )


def render_pdf_info(info: dict):
    """Render the PDF information panel."""
    st.subheader("📊 PDF Information")
    st.write(f"**Total pages:** {info['total_pages']}")
    st.write(f"**Number of booklets:** {info['num_booklets']}")

    if info["num_booklets"] > 1:
        with st.expander("Booklet details"):
            for booklet in info["booklets"]:
                st.write(
                    f"**Booklet {booklet['booklet_num']}:** "
                    f"Pages {booklet['start_page']}–{booklet['end_page']} "
                    f"({booklet['num_sheets']} sheets, {booklet['blanks_added']} blank)"
                )
    else:
        booklet = info["booklets"][0]
        st.write(f"**Sheets to print:** {booklet['num_sheets']}")
        st.write(f"**Blank pages added:** {booklet['blanks_added']}")


def handle_print(
    booklets: list[bytes],
    booklet_num: int,
    test_run: bool,
    sheet_num: int,
    pages_per_side: int,
):
    """Handle the print button action for a single booklet."""
    booklet_bytes = booklets[booklet_num - 1]

    if test_run:
        st.info(
            f"Test-Run: printing booklet **{booklet_num}**, sheet **{sheet_num}** only."
        )
        pdf_to_print = extract_sheet(booklet_bytes, sheet_num)
    else:
        st.info(f"Printing booklet **{booklet_num}**...")
        pdf_to_print = booklet_bytes

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(pdf_to_print)
        tmp_path = tmp.name

    result = print_pdf(tmp_path, pages_per_side=pages_per_side)
    if result.success:
        st.success(result.message)
    else:
        st.error(result.message)


def handle_print_all(booklets: list[bytes], pages_per_side: int):
    """Print all booklets, each as a separate print job."""
    st.info(f"Sending **{len(booklets)}** booklets as separate print jobs...")

    success_count = 0
    errors = []

    progress = st.progress(0)
    for i, booklet_bytes in enumerate(booklets):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(booklet_bytes)
            tmp_path = tmp.name

        result = print_pdf(tmp_path, pages_per_side=pages_per_side)
        if result.success:
            success_count += 1
        else:
            errors.append(f"Booklet {i + 1}: {result.message}")

        progress.progress((i + 1) / len(booklets))

    if success_count == len(booklets):
        st.success(f"✔ All {len(booklets)} booklets sent to printer successfully.")
    elif success_count > 0:
        st.warning(f"Sent {success_count}/{len(booklets)} booklets. Some failed:")
        for error in errors:
            st.error(error)
    else:
        st.error("All print jobs failed:")
        for error in errors:
            st.error(error)


def main():
    """Main entry point for the Streamlit app."""
    st.title("📘 PDF Booklet Printer")

    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
    test_run = st.checkbox("Enable Test-Run (print only a single sheet)")

    col1, col2 = st.columns(2)
    with col1:
        pages_per_side = st.selectbox(
            "Pages per side",
            options=[1, 2, 4, 6, 9, 16],
            index=1,  # Default to 2
            help="Number of document pages to print on each side of paper",
        )
    with col2:
        sheets_per_booklet = st.number_input(
            "Sheets per booklet",
            min_value=1,
            max_value=100,
            value=10,
            help="Number of paper sheets per booklet (each sheet = 4 pages)",
        )

    if uploaded:
        pdf_bytes = uploaded.read()
        info = get_booklet_info(pdf_bytes, sheets_per_booklet)

        render_pdf_info(info)

        # Booklet and sheet selectors
        booklet_num = 1
        sheet_num = 1

        if info["num_booklets"] > 1:
            booklet_num = st.number_input(
                "Booklet to print",
                min_value=1,
                max_value=info["num_booklets"],
                value=1,
                help="Select which booklet to print",
            )

        current_booklet = info["booklets"][booklet_num - 1]
        if test_run and current_booklet["num_sheets"] > 1:
            sheet_num = st.number_input(
                "Sheet to print (test run)",
                min_value=1,
                max_value=current_booklet["num_sheets"],
                value=1,
                help="Select which sheet to print for testing",
            )

        render_test_sheet_preview(pdf_bytes, info, booklet_num, sheet_num)

        st.subheader("📘 Booklet Creation")

        # Create all booklets
        if sheets_per_booklet * 4 >= info["total_pages"]:
            # Single booklet mode
            booklets = [create_booklet(pdf_bytes)]
        else:
            booklets = create_booklets(pdf_bytes, sheets_per_booklet)

        # Print buttons
        if info["num_booklets"] > 1 and not test_run:
            col1, col2 = st.columns(2)
            with col1:
                if st.button(f"Print Booklet {booklet_num}"):
                    handle_print(booklets, booklet_num, test_run, sheet_num, pages_per_side)
            with col2:
                if st.button(f"Print All {info['num_booklets']} Booklets"):
                    handle_print_all(booklets, pages_per_side)
        else:
            if st.button("Print Booklet"):
                handle_print(booklets, booklet_num, test_run, sheet_num, pages_per_side)


if __name__ == "__main__":
    main()
