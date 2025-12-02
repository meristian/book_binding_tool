"""Shared test fixtures."""

import io

import pytest
from pypdf import PdfWriter


@pytest.fixture
def sample_pdf_1_page() -> bytes:
    """Create a 1-page PDF for testing."""
    return _create_pdf_with_pages(1)


@pytest.fixture
def sample_pdf_4_pages() -> bytes:
    """Create a 4-page PDF for testing."""
    return _create_pdf_with_pages(4)


@pytest.fixture
def sample_pdf_5_pages() -> bytes:
    """Create a 5-page PDF for testing (requires padding)."""
    return _create_pdf_with_pages(5)


@pytest.fixture
def sample_pdf_8_pages() -> bytes:
    """Create an 8-page PDF for testing."""
    return _create_pdf_with_pages(8)


@pytest.fixture
def sample_pdf_12_pages() -> bytes:
    """Create a 12-page PDF for testing."""
    return _create_pdf_with_pages(12)


def _create_pdf_with_pages(num_pages: int) -> bytes:
    """Helper to create a PDF with a specified number of blank pages."""
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=612, height=792)  # Letter size

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()
