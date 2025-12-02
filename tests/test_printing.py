"""Tests for the printing module."""

from unittest.mock import MagicMock, patch

from book_binding_tool.printing import PrintResult, print_pdf


class TestPrintResult:
    """Tests for the PrintResult dataclass."""

    def test_success_result(self):
        result = PrintResult(success=True, message="Job sent")
        assert result.success is True
        assert result.message == "Job sent"

    def test_failure_result(self):
        result = PrintResult(success=False, message="Error occurred")
        assert result.success is False
        assert result.message == "Error occurred"


class TestPrintPdf:
    """Tests for print_pdf function."""

    def test_successful_print_default_pages_per_side(self):
        with patch("book_binding_tool.printing.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stderr="")

            result = print_pdf("/path/to/test.pdf")

            assert result.success is True
            assert result.message == "Print job sent successfully."

            mock_run.assert_called_once_with(
                [
                    "lp",
                    "-o",
                    "sides=two-sided-short-edge",
                    "-o",
                    "number-up=2",
                    "-o",
                    "orientation-requested=3",
                    "/path/to/test.pdf",
                ],
                capture_output=True,
                text=True,
            )

    def test_successful_print_custom_pages_per_side(self):
        with patch("book_binding_tool.printing.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stderr="")

            result = print_pdf("/path/to/test.pdf", pages_per_side=4)

            assert result.success is True

            mock_run.assert_called_once_with(
                [
                    "lp",
                    "-o",
                    "sides=two-sided-short-edge",
                    "-o",
                    "number-up=4",
                    "-o",
                    "orientation-requested=3",
                    "/path/to/test.pdf",
                ],
                capture_output=True,
                text=True,
            )

    def test_invalid_pages_per_side(self):
        result = print_pdf("/path/to/test.pdf", pages_per_side=3)

        assert result.success is False
        assert "Invalid pages_per_side" in result.message
        assert "3" in result.message

    def test_print_error_nonzero_return(self):
        with patch("book_binding_tool.printing.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr="No printers available")

            result = print_pdf("/path/to/test.pdf")

            assert result.success is False
            assert "Printing error:" in result.message
            assert "No printers available" in result.message

    def test_lp_command_not_found(self):
        with patch("book_binding_tool.printing.subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError()

            result = print_pdf("/path/to/test.pdf")

            assert result.success is False
            assert "lp" in result.message
            assert "CUPS" in result.message
