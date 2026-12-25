"""The web process: python -m assets.web. It gives the API and the dashboard, and does no CPU work."""

import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

import uvicorn
from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

from assets.asset import Asset, Kind, Refused, Status, check_content, check_file
from assets.bucket import LINK_SECONDS, Bucket, BucketDown, MissingFile
from assets.config import Settings
from assets.session import make_cookie, member_id
from assets.store import Store

DIST = Path(__file__).resolve().parent.parent / "dashboard" / "dist"
DAY = 24 * 3600


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


NOT_FOUND = (404, "not_found", "The asset does not exist.")


class NewUpload(BaseModel):
    upload_id: UUID
    name: str = Field(min_length=1, max_length=255)
    size: int


class AssetOut(BaseModel):
    id: str
    name: str
    kind: Kind
    status: Status
    reason: str | None
    created_at: int

    @classmethod
    def of(cls, asset: Asset) -> "AssetOut":
        return cls.model_validate(asset, from_attributes=True)


class UploadOut(BaseModel):
    asset: AssetOut
    upload_url: str | None  # None: the file of this upload is here already


class PageOut(BaseModel):
    assets: list[AssetOut]
    next: int | None  # the value of `before` for the next page


class LinkOut(BaseModel):
    url: str
    expires_in: int  # seconds


def create_app(settings: Settings, store: Store, bucket: Bucket, clock: Callable[[], float] = time.time) -> FastAPI:
    app = FastAPI(title="Asset storage")
    _add_errors(app)

    def signed_in(request: Request) -> str:
        member = member_id(request.cookies.get("session"), settings.session_secret, int(clock()))
        if member is None:
            raise ApiError(401, "not_signed_in", "Sign in to continue.")
        return member

    Member = Annotated[str, Depends(signed_in)]

    def find(member: str, asset_id: str) -> Asset:
        asset = store.find(member, asset_id)
        if asset is None:  # also for the asset of another member
            raise ApiError(*NOT_FOUND)
        return asset

    @app.get("/api/assets")
    def list_assets(
        member: Member, before: int | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 50
    ) -> PageOut:
        assets, following = store.page(member, before, limit)
        return PageOut(assets=[AssetOut.of(a) for a in assets], next=following)

    @app.post("/api/assets", status_code=201)
    def start_upload(new: NewUpload, member: Member, response: Response) -> UploadOut:
        """Step 1 of an upload. The browser then sends the file to upload_url."""
        kind = check_file(new.name, new.size)
        wanted = Asset(str(uuid4()), member, str(new.upload_id), new.name, kind, new.size, int(clock()))
        asset = store.add(wanted)
        if asset.id != wanted.id:
            response.status_code = 200  # the same request came before
        waits = asset.status is Status.UPLOADING
        url = bucket.upload_link(asset.original_key, asset.size) if waits else None
        return UploadOut(asset=AssetOut.of(asset), upload_url=url)

    @app.post("/api/assets/{asset_id}/uploaded")
    def finish_upload(asset_id: str, member: Member) -> AssetOut:
        """Step 2 of an upload. The browser sent the file, and the processing can start."""
        asset = find(member, asset_id)
        if asset.status is Status.UPLOADING:
            try:
                check_content(asset.kind, bucket.start_of(asset.original_key))
            except MissingFile:
                raise ApiError(409, "file_missing", "The file did not arrive. Upload it again.") from None
            except Refused:
                store.remove(asset)
                bucket.delete(asset.original_key)
                raise
            store.save(asset.uploaded(), was=asset.status)  # False: the same request came at the same time
            asset = find(member, asset_id)
        return AssetOut.of(asset)

    @app.get("/api/assets/{asset_id}/{use}")
    def link(asset_id: str, use: Literal["view", "download"], member: Member) -> LinkOut:
        asset = find(member, asset_id)
        if asset.status is not Status.READY:
            raise ApiError(409, "not_ready", "The asset is not ready.")
        try:
            bucket.check(asset.copy_key)
        except MissingFile:
            raise ApiError(*NOT_FOUND) from None
        url = bucket.link(asset.copy_key, asset.download_name if use == "download" else None)
        return LinkOut(url=url, expires_in=LINK_SECONDS)

    @app.delete("/api/assets/{asset_id}", status_code=204)
    def delete(asset_id: str, member: Member) -> None:
        while True:
            asset = find(member, asset_id)
            if asset.status in (Status.READY, Status.FAILED):
                bucket.delete(asset.copy_key, asset.original_key)  # first: if it fails, the member can try again
                store.remove(asset)
                return
            if store.remove(asset):  # a worker that has the asset sees this, and deletes what it made
                try:
                    bucket.delete(asset.original_key, asset.copy_key)  # a failed attempt can leave a copy
                except BucketDown:
                    pass  # the worker cleans the temporary area
                return
            # the status changed between the read and the delete: look again

    @app.get("/sign-in")
    def sign_in() -> RedirectResponse:
        return RedirectResponse(settings.sign_in_url)

    if settings.dev_members:
        _add_dev_sign_in(app, settings, clock)
    if DIST.is_dir():  # npm run dev and the tests of the server need no build
        app.mount("/", StaticFiles(directory=DIST, html=True))
    return app


def _add_errors(app: FastAPI) -> None:
    """Each error has one form: {"error": {"code", "message"}}."""

    def answer(status: int, code: str, message: str) -> JSONResponse:
        return JSONResponse({"error": {"code": code, "message": message}}, status)

    @app.exception_handler(ApiError)
    def api_error(_: Request, e: ApiError) -> JSONResponse:
        return answer(e.status, e.code, e.message)

    @app.exception_handler(Refused)
    def refused(_: Request, e: Refused) -> JSONResponse:
        return answer(400, e.code, e.message)

    @app.exception_handler(BucketDown)
    def bucket_down(_: Request, e: BucketDown) -> JSONResponse:
        return answer(503, "storage_down", "The storage does not answer. Try again later.")

    @app.exception_handler(RequestValidationError)
    def bad_request(_: Request, e: RequestValidationError) -> JSONResponse:
        first = e.errors()[0]
        return answer(400, "bad_request", f"{'.'.join(str(p) for p in first['loc'][1:])}: {first['msg']}")

    @app.exception_handler(HTTPException)
    def http_error(_: Request, e: HTTPException) -> JSONResponse:
        return answer(e.status_code, "not_found" if e.status_code == 404 else "bad_request", str(e.detail))


def _add_dev_sign_in(app: FastAPI, settings: Settings, clock: Callable[[], float]) -> None:
    """The stand-in for the other project that signs the members in. Only with DEV_MEMBERS."""

    @app.get("/dev/sign-in")
    def members() -> HTMLResponse:
        links = "".join(f'<li><a href="/dev/sign-in/{m}">{m}</a></li>' for m in settings.dev_members)
        return HTMLResponse(f"<!doctype html><title>Sign in</title><h1>Sign in as</h1><ul>{links}</ul>")

    @app.get("/dev/sign-in/{member}")
    def sign_in_as(member: str) -> RedirectResponse:
        if member not in settings.dev_members:
            raise ApiError(404, "not_found", "The member does not exist.")
        answer = RedirectResponse("/")
        cookie = make_cookie(member, int(clock()) + DAY, settings.session_secret)
        answer.set_cookie("session", cookie, max_age=DAY, httponly=True, samesite="lax")
        return answer


def main() -> None:
    settings = Settings.from_env(os.environ)
    app = create_app(settings, Store(settings.database), Bucket(settings))
    uvicorn.run(app, host="127.0.0.1", port=settings.port, log_level="warning")


if __name__ == "__main__":
    main()
