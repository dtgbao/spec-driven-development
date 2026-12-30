import logging
import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import Request, Response

from app.logs import correlation_id

log = logging.getLogger(__name__)


async def request_log(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    """Gives each request its ID, and writes one line at its end."""
    correlation_id.set(str(uuid4()))
    start, status = time.perf_counter(), 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = getattr(request.scope.get("route"), "path", None)
        context = {
            "method": request.method,
            "route": route,
            "status": status,
            "duration_ms": round((time.perf_counter() - start) * 1000),
        }
        log.log(logging.ERROR if status >= 500 else logging.INFO, "request_ended", extra={"context": context})
