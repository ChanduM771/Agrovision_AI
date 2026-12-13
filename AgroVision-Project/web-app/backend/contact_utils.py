import re


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ContactError(ValueError):
    pass


def normalize_contact(raw: str) -> tuple[str, str]:
    value = (raw or "").strip()
    if not value:
        raise ContactError("Enter your email address or phone number.")
    if "@" in value:
        email = value.lower()
        if not EMAIL_RE.match(email) or len(email) > 254:
            raise ContactError("Enter a valid email address.")
        return "email", email

    cleaned = re.sub(r"[\s\-().]", "", value)
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if cleaned.startswith("+"):
        digits = cleaned[1:]
        if not digits.isdigit() or not 8 <= len(digits) <= 15 or digits[0] == "0":
            raise ContactError("Enter a valid phone number with country code, like +91 98765 43210.")
        return "phone", "+" + digits
    if not cleaned.isdigit():
        raise ContactError("Enter a valid email address or phone number.")
    if len(cleaned) == 10 and cleaned[0] in "6789":
        return "phone", "+91" + cleaned
    if len(cleaned) == 12 and cleaned.startswith("91") and cleaned[2] in "6789":
        return "phone", "+" + cleaned
    raise ContactError("Add the country code to your phone number, like +91 98765 43210.")
