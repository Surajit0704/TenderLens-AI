"""
Text Processing Utilities Module.

Provides text cleaning, normalization, and whitespace sanitization routines
for PDF text streams prior to chunking and vector indexing.
"""

import re


def clean_text(text: str) -> str:
    """
    Cleans and normalizes extracted PDF text stream:
    1. Converts CRLF (\r\n) and CR (\r) to standard LF (\n).
    2. Strips non-printable ASCII control characters.
    3. Collapses multiple horizontal spaces/tabs on each line to a single space.
    4. Limits consecutive blank lines to a maximum of 2 (\n\n).
    5. Trims leading and trailing whitespace.

    Args:
        text: Raw text string extracted from PDF page.

    Returns:
        Cleaned, normalized text string.
    """
    if not text:
        return ""

    # Step 1: Normalize line endings to \n
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")

    # Step 2: Strip non-printable ASCII control characters (preserving \n and \t during regex filtering)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", cleaned)

    # Step 3: Collapse multiple horizontal spaces and tabs into a single space (per line)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)

    # Step 4: Replace lines that contain only whitespace with empty lines
    cleaned = re.sub(r"\n[ \t]+\n", "\n\n", cleaned)

    # Step 5: Replace 3 or more consecutive newlines with double newlines (\n\n)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    # Step 6: Trim leading and trailing whitespace
    return cleaned.strip()
