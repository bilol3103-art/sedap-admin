"""Structured API exceptions mapped cleanly to HTTP status codes."""

from typing import Dict, Optional


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        message: str,
        fields: Optional[Dict[str, str]] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.fields = fields or {}


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Tizimga kirish talab qilinadi") -> None:
        super().__init__(401, message)


class ForbiddenError(AppError):
    def __init__(self, message: str = "Bu amal uchun ruxsatingiz yo‘q") -> None:
        super().__init__(403, message)


class NotFoundError(AppError):
    def __init__(self, message: str = "Ma’lumot topilmadi") -> None:
        super().__init__(404, message)


class ConflictError(AppError):
    def __init__(self, message: str, fields: Optional[Dict[str, str]] = None) -> None:
        super().__init__(409, message, fields)


class ValidationError(AppError):
    def __init__(
        self,
        message: str = "Kiritilgan ma’lumotlarni tekshiring",
        fields: Optional[Dict[str, str]] = None,
    ) -> None:
        super().__init__(422, message, fields)
