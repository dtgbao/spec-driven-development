from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.shared.exceptions import NotFoundError


async def not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


def add_shared_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(NotFoundError, not_found_handler)
