"""Lightweight regex-based route dispatcher for REST API."""

import re
from typing import Callable, Dict, List, Pattern, Tuple

from server.shared.errors import NotFoundError
from server.shared.http_utils import RequestContext, Response

Handler = Callable[[RequestContext], Response]


class Router:
    def __init__(self) -> None:
        self._routes: List[Tuple[str, Pattern[str], Handler]] = []

    def add(self, method: str, pattern: str, handler: Handler) -> None:
        regex = re.sub(r":([a-zA-Z_][a-zA-Z0-9_]*)", r"(?P<\1>[^/]+)", pattern)
        compiled = re.compile(f"^{regex}$")
        self._routes.append((method.upper(), compiled, handler))

    def match(self, method: str, path: str) -> Tuple[Handler, Dict[str, str]]:
        method_upper = method.upper()
        for route_method, pattern, handler in self._routes:
            if route_method != method_upper:
                continue
            matched = pattern.match(path)
            if matched:
                return handler, matched.groupdict()
        raise NotFoundError(f"Yo‘l topilmadi: {method_upper} {path}")
