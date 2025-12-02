"""CUPS printing functionality for booklet PDFs."""

import subprocess
from dataclasses import dataclass


@dataclass
class PrintResult:
    """Result of a print operation."""

    success: bool
    message: str


def print_pdf(path: str, pages_per_side: int = 2) -> PrintResult:
    """
    Print a PDF using CUPS with booklet print options.

    Options used:
        sides=two-sided-short-edge
        number-up=<pages_per_side>
        orientation-requested=3

    Args:
        path: Path to the PDF file to print.
        pages_per_side: Number of pages to print per side (1, 2, 4, 6, 9, or 16).

    Returns:
        PrintResult indicating success or failure with a message.
    """
    valid_values = {1, 2, 4, 6, 9, 16}
    if pages_per_side not in valid_values:
        return PrintResult(
            success=False,
            message=f"Invalid pages_per_side: {pages_per_side}. "
            f"Must be one of {sorted(valid_values)}.",
        )

    cmd = [
        "lp",
        "-o",
        "sides=two-sided-short-edge",
        "-o",
        f"number-up={pages_per_side}",
        "-o",
        "orientation-requested=3",
        path,
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            return PrintResult(success=False, message=f"Printing error: {result.stderr}")
        return PrintResult(success=True, message="Print job sent successfully.")
    except FileNotFoundError:
        return PrintResult(
            success=False, message="Printing failed: 'lp' command not found (CUPS not installed?)."
        )
