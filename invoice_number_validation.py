"""Length checks for Bisleri's known invoice-number series.

Only TON and MUM invoice identifiers are constrained; never invent digits,
truncate values, or silently change any identifier read from an invoice.
"""

INVOICE_SERIES_LENGTHS = {"TON": 12, "MUM": 15}


def invoice_number_issue(value):
    """Return a description of a known-series mismatch, otherwise None."""
    if not isinstance(value, str):
        return None
    # Recognize the series even if OCR left surrounding whitespace.
    series = value.strip()[:3].upper()
    expected = INVOICE_SERIES_LENGTHS.get(series)
    if expected is None:
        return None
    if len(value) != expected or any(char.isspace() for char in value):
        return (
            f"{series} requires exactly {expected} characters including the "
            f"prefix, with no spaces (read {len(value)} characters)."
        )
    return None


def invoice_number_issues(records):
    """List 1-based review rows and mismatch details, preserving their values."""
    issues = []
    for row, record in enumerate(records, start=1):
        value = record.get("Invoice No.", record.get("Invoice No", ""))
        issue = invoice_number_issue(value)
        if issue:
            issues.append({"Row": row, "Invoice No.": value, "Issue": issue})
    return issues


def require_valid_invoice_numbers(records):
    """Reject malformed known-series identifiers before an export can save data."""
    issues = invoice_number_issues(records)
    if issues:
        raise ValueError(
            f"{len(issues)} TON/MUM invoice number(s) need correction before export."
        )
