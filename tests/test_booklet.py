"""Tests for the booklet module."""

import io

from pypdf import PdfReader

from book_binding_tool.booklet import (
    _calculate_imposition_order,
    _calculate_padded_page_count,
    create_booklet,
    extract_first_sheet,
    get_booklet_info,
)


class TestCalculatePaddedPageCount:
    """Tests for _calculate_padded_page_count."""

    def test_already_divisible_by_4(self):
        assert _calculate_padded_page_count(4) == 4
        assert _calculate_padded_page_count(8) == 8
        assert _calculate_padded_page_count(12) == 12

    def test_needs_padding_by_1(self):
        assert _calculate_padded_page_count(3) == 4
        assert _calculate_padded_page_count(7) == 8
        assert _calculate_padded_page_count(11) == 12

    def test_needs_padding_by_2(self):
        assert _calculate_padded_page_count(2) == 4
        assert _calculate_padded_page_count(6) == 8
        assert _calculate_padded_page_count(10) == 12

    def test_needs_padding_by_3(self):
        assert _calculate_padded_page_count(1) == 4
        assert _calculate_padded_page_count(5) == 8
        assert _calculate_padded_page_count(9) == 12


class TestCalculateImpositionOrder:
    """Tests for _calculate_imposition_order."""

    def test_4_pages(self):
        # For 4 pages: [3, 0, 1, 2] (last, first, second, second-last)
        result = _calculate_imposition_order(4)
        assert result == [3, 0, 1, 2]

    def test_8_pages(self):
        # For 8 pages (2 sheets):
        # Sheet 1: [7, 0, 1, 6]
        # Sheet 2: [5, 2, 3, 4]
        result = _calculate_imposition_order(8)
        assert result == [7, 0, 1, 6, 5, 2, 3, 4]

    def test_12_pages(self):
        # For 12 pages (3 sheets):
        # Sheet 1: [11, 0, 1, 10]
        # Sheet 2: [9, 2, 3, 8]
        # Sheet 3: [7, 4, 5, 6]
        result = _calculate_imposition_order(12)
        assert result == [11, 0, 1, 10, 9, 2, 3, 8, 7, 4, 5, 6]


class TestGetBookletInfo:
    """Tests for get_booklet_info."""

    def test_4_page_pdf(self, sample_pdf_4_pages):
        info = get_booklet_info(sample_pdf_4_pages)
        assert info["total_pages"] == 4
        assert info["blanks_added"] == 0
        assert info["padded_total"] == 4
        assert info["num_sheets"] == 1

    def test_5_page_pdf(self, sample_pdf_5_pages):
        info = get_booklet_info(sample_pdf_5_pages)
        assert info["total_pages"] == 5
        assert info["blanks_added"] == 3
        assert info["padded_total"] == 8
        assert info["num_sheets"] == 2

    def test_8_page_pdf(self, sample_pdf_8_pages):
        info = get_booklet_info(sample_pdf_8_pages)
        assert info["total_pages"] == 8
        assert info["blanks_added"] == 0
        assert info["padded_total"] == 8
        assert info["num_sheets"] == 2

    def test_12_page_pdf(self, sample_pdf_12_pages):
        info = get_booklet_info(sample_pdf_12_pages)
        assert info["total_pages"] == 12
        assert info["blanks_added"] == 0
        assert info["padded_total"] == 12
        assert info["num_sheets"] == 3


class TestCreateBooklet:
    """Tests for create_booklet."""

    def test_creates_valid_pdf(self, sample_pdf_4_pages):
        result = create_booklet(sample_pdf_4_pages)
        # Verify it's a valid PDF
        reader = PdfReader(io.BytesIO(result))
        assert len(reader.pages) == 4

    def test_4_page_booklet_has_4_pages(self, sample_pdf_4_pages):
        result = create_booklet(sample_pdf_4_pages)
        reader = PdfReader(io.BytesIO(result))
        assert len(reader.pages) == 4

    def test_5_page_booklet_has_8_pages_after_padding(self, sample_pdf_5_pages):
        result = create_booklet(sample_pdf_5_pages)
        reader = PdfReader(io.BytesIO(result))
        assert len(reader.pages) == 8

    def test_8_page_booklet_has_8_pages(self, sample_pdf_8_pages):
        result = create_booklet(sample_pdf_8_pages)
        reader = PdfReader(io.BytesIO(result))
        assert len(reader.pages) == 8

    def test_12_page_booklet_has_12_pages(self, sample_pdf_12_pages):
        result = create_booklet(sample_pdf_12_pages)
        reader = PdfReader(io.BytesIO(result))
        assert len(reader.pages) == 12

    def test_1_page_booklet_pads_to_4_pages(self, sample_pdf_1_page):
        result = create_booklet(sample_pdf_1_page)
        reader = PdfReader(io.BytesIO(result))
        assert len(reader.pages) == 4


class TestExtractFirstSheet:
    """Tests for extract_first_sheet."""

    def test_extracts_4_pages_from_8_page_booklet(self, sample_pdf_8_pages):
        booklet = create_booklet(sample_pdf_8_pages)
        first_sheet = extract_first_sheet(booklet)
        reader = PdfReader(io.BytesIO(first_sheet))
        assert len(reader.pages) == 4

    def test_extracts_all_pages_from_4_page_booklet(self, sample_pdf_4_pages):
        booklet = create_booklet(sample_pdf_4_pages)
        first_sheet = extract_first_sheet(booklet)
        reader = PdfReader(io.BytesIO(first_sheet))
        assert len(reader.pages) == 4

    def test_handles_pdf_with_fewer_than_4_pages(self):
        # Create a PDF with only 2 pages
        from tests.conftest import _create_pdf_with_pages

        small_pdf = _create_pdf_with_pages(2)

        first_sheet = extract_first_sheet(small_pdf)
        reader = PdfReader(io.BytesIO(first_sheet))
        assert len(reader.pages) == 2
