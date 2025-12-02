"""Streamlit UI for the PDF booklet printer."""

import tempfile

import streamlit as st

from book_binding_tool.booklet import create_booklet, extract_first_sheet, get_booklet_info
from book_binding_tool.printing import print_pdf


def render_test_sheet_preview(info: dict):
    """Render a visual preview of what the first test sheet should look like."""
    st.subheader("🧾 First Test Sheet Preview")
    st.caption("Verify this matches your printed test sheet before full printing")

    total = info["padded_total"]
    last_page = total
    second_last = total - 1

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Front side** (faces up first)")
        st.markdown(
            f"""
<div style="display: flex; gap: 4px; justify-content: center;">
    <div style="width: 120px; height: 160px; border: 2px solid #666; border-radius: 4px;
                display: flex; align-items: center; justify-content: center;
                background: linear-gradient(135deg, #f5f5f5 0%, #e0e0e0 100%);
                font-size: 28px; font-weight: bold; color: #333;">
        {last_page}
    </div>
    <div style="width: 120px; height: 160px; border: 2px solid #666; border-radius: 4px;
                display: flex; align-items: center; justify-content: center;
                background: linear-gradient(135deg, #f5f5f5 0%, #e0e0e0 100%);
                font-size: 28px; font-weight: bold; color: #333;">
        1
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown("**Back side** (flip along long edge)")
        st.markdown(
            f"""
<div style="display: flex; gap: 4px; justify-content: center;">
    <div style="width: 120px; height: 160px; border: 2px solid #666; border-radius: 4px;
                display: flex; align-items: center; justify-content: center;
                background: linear-gradient(135deg, #f5f5f5 0%, #e0e0e0 100%);
                font-size: 28px; font-weight: bold; color: #333;">
        2
    </div>
    <div style="width: 120px; height: 160px; border: 2px solid #666; border-radius: 4px;
                display: flex; align-items: center; justify-content: center;
                background: linear-gradient(135deg, #f5f5f5 0%, #e0e0e0 100%);
                font-size: 28px; font-weight: bold; color: #333;">
        {second_last}
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown(
        """
<div style="text-align: center; margin-top: 16px; padding: 12px;
            background: #f0f7ff; border-radius: 8px; border: 1px solid #cce0ff;">
    <strong>When folded:</strong> Page <strong>1</strong> is on the right-hand front cover,
    page <strong>2</strong> follows inside.
</div>
""",
        unsafe_allow_html=True,
    )


def render_pdf_info(info: dict):
    """Render the PDF information panel."""
    st.subheader("📊 PDF Information")
    st.write(f"**Total pages:** {info['total_pages']}")
    st.write(f"**Blank pages added:** {info['blanks_added']}")
    st.write(f"**Sheets to print:** {info['num_sheets']}")


def handle_print(booklet_bytes: bytes, test_run: bool, pages_per_side: int):
    """Handle the print button action."""
    if test_run:
        st.info("Test-Run enabled: only the *first sheet* will be printed.")
        sheet_bytes = extract_first_sheet(booklet_bytes)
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
    test_run = st.checkbox("Enable Test-Run (print only the first sheet)")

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
        render_test_sheet_preview(info)

        st.subheader("📘 Booklet Creation")
        booklet_bytes = create_booklet(pdf_bytes)

        if st.button("Print Booklet"):
            handle_print(booklet_bytes, test_run, pages_per_side)


if __name__ == "__main__":
    main()
