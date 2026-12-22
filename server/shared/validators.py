"""Validation helpers returning field-level Uzbek error messages."""

import re
from typing import Any, Dict, Optional, Set

from server.shared.errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")


def require_str(
    data: Dict[str, Any],
    key: str,
    label: str,
    fields: Dict[str, str],
    min_len: int = 1,
    max_len: int = 200,
) -> str:
    val = data.get(key)
    if not isinstance(val, str):
        fields[key] = f"{label} kiritilishi shart"
        return ""
    cleaned = val.strip()
    if len(cleaned) < min_len:
        fields[key] = f"{label} kamida {min_len} ta belgidan iborat bo‘lishi kerak"
    elif len(cleaned) > max_len:
        fields[key] = f"{label} {max_len} ta belgidan oshmasligi kerak"
    return cleaned


def optional_str(
    data: Dict[str, Any],
    key: str,
    label: str,
    fields: Dict[str, str],
    max_len: int = 500,
) -> str:
    val = data.get(key)
    if val is None or val == "":
        return ""
    if not isinstance(val, str):
        fields[key] = f"{label} matn bo‘lishi kerak"
        return ""
    cleaned = val.strip()
    if len(cleaned) > max_len:
        fields[key] = f"{label} {max_len} ta belgidan oshmasligi kerak"
    return cleaned


def require_int(
    data: Dict[str, Any],
    key: str,
    label: str,
    fields: Dict[str, str],
    min_val: int = 1,
    max_val: int = 100_000_000,
) -> Optional[int]:
    val = data.get(key)
    if isinstance(val, bool) or val is None or val == "":
        fields[key] = f"{label} butun son bo‘lishi kerak"
        return None
    try:
        parsed = int(val)
    except (TypeError, ValueError):
        fields[key] = f"{label} butun son bo‘lishi kerak"
        return None
    if isinstance(val, float) and not val.is_integer():
        fields[key] = f"{label} butun son bo‘lishi kerak"
        return None
    if parsed < min_val:
        fields[key] = f"{label} kamida {min_val} bo‘lishi kerak"
    elif parsed > max_val:
        fields[key] = f"{label} {max_val} dan oshmasligi kerak"
    return parsed


def require_enum(
    data: Dict[str, Any],
    key: str,
    label: str,
    allowed: Set[str],
    fields: Dict[str, str],
) -> str:
    val = data.get(key)
    if not isinstance(val, str) or val not in allowed:
        opts = ", ".join(sorted(allowed))
        fields[key] = f"{label} quyidagilardan biri bo‘lishi kerak: {opts}"
        return ""
    return val


def validate_email(value: str, key: str, fields: Dict[str, str], required: bool = False) -> None:
    if not value:
        if required:
            fields[key] = "Email kiritilishi shart"
        return
    if not EMAIL_RE.match(value):
        fields[key] = "Email formati noto‘g‘ri"


def validate_phone(value: str, key: str, fields: Dict[str, str]) -> None:
    if not value or not PHONE_RE.match(value):
        fields[key] = "Telefon raqami formati noto‘g‘ri (masalan: +998 90 123 45 67)"


def ensure_no_errors(fields: Dict[str, str], message: str = "Kiritilgan ma’lumotlarni tekshiring") -> None:
    if fields:
        raise ValidationError(message, fields)
