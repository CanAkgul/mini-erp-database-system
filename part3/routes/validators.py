"""Small shared input-validation helpers (server-side validation)."""
from datetime import datetime


def to_int(value, field, errors, min_value=None, max_value=None):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        errors.append(f"{field} must be a whole number.")
        return None
    if min_value is not None and number < min_value:
        errors.append(f"{field} must be at least {min_value}.")
    if max_value is not None and number > max_value:
        errors.append(f"{field} must be at most {max_value}.")
    return number


def to_date(value, field, errors, fmt="%Y-%m-%d"):
    try:
        return datetime.strptime(str(value).strip(), fmt)
    except (TypeError, ValueError):
        errors.append(f"{field} must be a valid date.")
        return None


def required_text(value, field, errors, min_len=1, max_len=255):
    text = (value or "").strip()
    if len(text) < min_len:
        errors.append(f"{field} is required" + (f" (min {min_len} characters)." if min_len > 1 else "."))
    elif len(text) > max_len:
        errors.append(f"{field} must be at most {max_len} characters.")
    return text
