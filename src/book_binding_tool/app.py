"""Streamlit UI for the PDF booklet printer."""

import tempfile

import pypdfium2 as pdfium
import streamlit as st
from PIL import Image

from book_binding_tool.booklet import (
    create_booklet,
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


def render_test_sheet_preview(pdf_bytes: bytes, info: dict, sheet_num: int):
    """Render a visual preview of what the test sheet should look like."""
    st.subheader(f"🧾 Test Sheet {sheet_num} Preview")
    st.caption("Verify this matches your printed test sheet before full printing")

    total_pages = info["total_pages"]
    padded_total = info["padded_total"]

    front_left, front_right, back_left, back_right = get_sheet_page_numbers(
        padded_total, sheet_num
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Front side** (faces up first)")
        img_col1, img_col2 = st.columns(2)
        with img_col1:
            img = render_page_image(pdf_bytes, front_left, total_pages)
            st.image(img, caption=f"Page {front_left}", width=PREVIEW_WIDTH)
        with img_col2:
            img = render_page_image(pdf_bytes, front_right, total_pages)
            st.image(img, caption=f"Page {front_right}", width=PREVIEW_WIDTH)

    with col2:
        st.markdown("**Back side** (flip along short edge)")
        img_col1, img_col2 = st.columns(2)
        with img_col1:
            img = render_page_image(pdf_bytes, back_left, total_pages)
            st.image(img, caption=f"Page {back_left}", width=PREVIEW_WIDTH)
        with img_col2:
            img = render_page_image(pdf_bytes, back_right, total_pages)
            st.image(img, caption=f"Page {back_right}", width=PREVIEW_WIDTH)

    st.info(
        f"**Sheet {sheet_num}:** Front-right is page **{front_right}**, "
        f"back-left is page **{back_left}**."
    )


def render_pdf_info(info: dict):
    """Render the PDF information panel."""
    st.subheader("📊 PDF Information")
    st.write(f"**Total pages:** {info['total_pages']}")
    st.write(f"**Blank pages added:** {info['blanks_added']}")
    st.write(f"**Sheets to print:** {info['num_sheets']}")


def handle_print(booklet_bytes: bytes, test_run: bool, sheet_num: int, pages_per_side: int):
    """Handle the print button action."""
    if test_run:
        st.info(f"Test-Run enabled: only sheet **{sheet_num}** will be printed.")
        sheet_bytes = extract_sheet(booklet_bytes, sheet_num)
        pdf_to_print = sheet_bytes
    else:
        st.info("Printing full booklet...")
        pdf_to_print = booklet_bytes

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(pdf_to_print)
        tmp_path = tmp.name

    result = print_pdf(tmp_path, pages_per_side=pages_per_side)
    if result.success:
        st.success(result.message)
    else:
        st.error(result.message)


def main():
    """Main entry point for the Streamlit app."""
    st.title("📘 PDF Booklet Printer")

    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
    test_run = st.checkbox("Enable Test-Run (print only a single sheet)")

    pages_per_side = st.selectbox(
        "Pages per side",
        options=[1, 2, 4, 6, 9, 16],
        index=1,  # Default to 2
        help="Number of document pages to print on each side of paper",
    )

    if uploaded:
        pdf_bytes = uploaded.read()
        info = get_booklet_info(pdf_bytes)

        render_pdf_info(info)

        # Sheet selector for test runs
        sheet_num = 1
        if test_run and info["num_sheets"] > 1:
            sheet_num = st.number_input(
                "Sheet to print",
                min_value=1,
                max_value=info["num_sheets"],
                value=1,
                help="Select which sheet to print for testing",
            )

        render_test_sheet_preview(pdf_bytes, info, sheet_num)

        st.subheader("📘 Booklet Creation")
        booklet_bytes = create_booklet(pdf_bytes)

        if st.button("Print Booklet"):
            handle_print(booklet_bytes, test_run, sheet_num, pages_per_side)


if __name__ == "__main__":
    main()
