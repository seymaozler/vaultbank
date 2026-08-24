from datetime import date


def validate_id_dates(issue_date: date, expiry_date: date) -> None:
    """Pure validation logic — no framework dependency, no exceptions
    tied to HTTP. The schema layer decides how to surface this."""
    if expiry_date <= issue_date:
        raise ValueError("ID expiry date must be after the issue date")