"""The API, with a real database and a real bucket."""

import time
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

import assets.bucket
from assets.config import Settings
from assets.session import make_cookie
from assets.web import create_app
from tests.conftest import DEV, NOW, error


def test_an_upload_becomes_a_file_to_view(ana, worker, files, bucket):
    asset_id = ana.upload(files["png"])
    assert ana.asset(asset_id) == {
        "id": asset_id, "name": "cat.png", "kind": "image", "status": "processing", "reason": None, "created_at": NOW,
    }  # fmt: skip
    assert error(ana.link(asset_id)) == (409, "not_ready")
    worker.work_once()
    assert ana.asset(asset_id)["status"] == "ready"
    assert bucket.keys() == [f"assets/{asset_id}.webp"]  # the original is gone
    link = ana.link(asset_id).json()
    file = httpx.get(link["url"])
    assert (file.status_code, file.headers["content-type"], link["expires_in"]) == (200, "image/webp", 900)
    assert "content-disposition" not in file.headers


def test_a_download_has_the_name_of_the_asset(ana, worker, files):
    asset_id = ana.upload(files["png"], name="Été 1.png")
    worker.work_once()
    file = httpx.get(ana.link(asset_id, "download").json()["url"])
    assert file.headers["content-disposition"] == "attachment; filename*=UTF-8''%C3%89t%C3%A9%201.webp"


def test_a_link_ends(ana, worker, files, monkeypatch):
    asset_id = ana.upload(files["png"])
    worker.work_once()
    assert "X-Amz-Expires=900" in ana.link(asset_id).json()["url"]
    monkeypatch.setattr(assets.bucket, "LINK_SECONDS", 1)
    url = ana.link(asset_id).json()["url"]
    time.sleep(2.1)
    assert httpx.get(url).status_code == 403


@pytest.mark.parametrize("change", [{"name": "a.pdf"}, {"size": 0}, {"size": 21 * 2**20}])
def test_a_refused_file_makes_no_asset(ana, files, change):
    response = ana.start(files["png"], **change)
    assert response.status_code == 400
    assert response.json()["error"]["message"]
    assert ana.assets() == []


def test_a_wrong_content_is_refused_after_the_upload(ana, files, bucket):
    started = ana.start(files["text"]).json()
    httpx.put(started["upload_url"], content=files["text"].read_bytes())
    assert error(ana.http.post(f"/api/assets/{started['asset']['id']}/uploaded")) == (400, "wrong_content")
    assert ana.assets() == [] and bucket.keys() == []


def test_the_storage_refuses_another_size(ana, files):
    started = ana.start(files["png"]).json()
    assert httpx.put(started["upload_url"], content=b"longer or shorter").status_code == 403


def test_a_file_that_did_not_arrive_is_not_processed(ana, files, worker):
    asset_id = ana.start(files["png"]).json()["asset"]["id"]
    assert error(ana.http.post(f"/api/assets/{asset_id}/uploaded")) == (409, "file_missing")
    assert not worker.work_once()


def test_the_same_upload_makes_one_asset(ana, files, worker):
    upload_id = str(uuid4())
    first = ana.start(files["png"], upload_id)
    again = ana.start(files["png"], upload_id)
    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json()["upload_url"]  # the file is not there, so the browser can send it
    asset_id = ana.upload(files["png"], upload_id=upload_id)
    assert ana.start(files["png"], upload_id).json()["upload_url"] is None
    assert ana.http.post(f"/api/assets/{asset_id}/uploaded").status_code == 200  # this step can come again too
    assert len(ana.assets()) == 1
    ana.upload(files["png"])
    assert len(ana.assets()) == 2  # a second upload of the same file


def test_the_list_has_pages(ana, files):
    ids = [ana.start(files["png"]).json()["asset"]["id"] for _ in range(3)]
    first = ana.http.get("/api/assets?limit=2").json()
    second = ana.http.get(f"/api/assets?limit=2&before={first['next']}").json()
    assert [a["id"] for a in first["assets"] + second["assets"]] == ids[::-1]
    assert second["next"] is None


def test_another_member_sees_an_unknown_asset(ana, ben, worker, files):
    asset_id = ana.upload(files["png"])
    worker.work_once()
    assert ben.assets() == []
    for request in (
        ben.link,
        lambda i: ben.link(i, "download"),
        ben.delete,
        lambda i: ben.http.post(f"/api/assets/{i}/uploaded"),
    ):
        mine, unknown = request(asset_id), request(str(uuid4()))
        assert (mine.status_code, mine.content) == (404, unknown.content)
    assert ana.asset(asset_id)["status"] == "ready"


@pytest.mark.parametrize(
    "cookie",
    [None, "", "ana", make_cookie("ana", NOW, b"dev-secret"), make_cookie("ana", NOW + 9, b"other"), "ana.x.y"],
)
def test_a_request_without_a_valid_session_is_refused(app, cookie):
    http = TestClient(app, cookies={"session": cookie} if cookie is not None else {})
    for method, path in (("GET", ""), ("POST", ""), ("GET", "/x/view"), ("POST", "/x/uploaded"), ("DELETE", "/x")):
        assert error(http.request(method, f"/api/assets{path}")) == (401, "not_signed_in")


def test_each_error_has_one_form(ana):
    assert error(ana.http.post("/api/assets", json={"name": "a.png"})) == (400, "bad_request")
    assert error(ana.http.get("/api/assets?limit=101")) == (400, "bad_request")
    assert error(ana.http.get("/api/nothing")) == (404, "not_found")


def test_a_delete_leaves_nothing(ana, worker, files, bucket):
    asset_id = ana.upload(files["png"])
    worker.work_once()
    url = ana.link(asset_id).json()["url"]
    assert ana.delete(asset_id).status_code == 204
    assert ana.assets() == [] and bucket.keys() == []
    assert httpx.get(url).status_code == 404
    assert error(ana.delete(asset_id)) == (404, "not_found")


def test_a_delete_before_the_processing_leaves_nothing(ana, worker, files, bucket):
    waiting, sending = ana.upload(files["png"]), ana.start(files["png"]).json()
    assert ana.delete(waiting).status_code == ana.delete(sending["asset"]["id"]).status_code == 204
    assert not worker.work_once()
    assert bucket.keys() == []
    httpx.put(sending["upload_url"], content=files["png"].read_bytes())  # the link still works
    worker.clean()
    assert bucket.keys() == []


def test_a_storage_that_does_not_answer_changes_nothing(ana, worker, files, settings, store, bucket_down, clock):
    asset_id = ana.upload(files["png"])
    worker.work_once()
    http = TestClient(create_app(settings, store, bucket_down, clock), cookies=dict(ana.http.cookies))
    for request in (http.get(f"/api/assets/{asset_id}/view"), http.delete(f"/api/assets/{asset_id}")):
        assert error(request) == (503, "storage_down")
    assert ana.asset(asset_id)["status"] == "ready"


def test_the_sign_in_of_the_development(app, settings, store, bucket):
    http = TestClient(app)
    assert "ben" in http.get("/sign-in").text
    assert error(http.get("/dev/sign-in/eve")) == (404, "not_found")
    assert http.get("/dev/sign-in/ben", follow_redirects=False).cookies["session"].startswith("ben.")


def test_production_has_no_sign_in_for_the_development(store, bucket):
    settings = Settings.from_env({**DEV, "DEV_MEMBERS": "", "SIGN_IN_URL": "https://members.example/"})
    http = TestClient(create_app(settings, store, bucket))
    assert http.get("/sign-in", follow_redirects=False).headers["location"] == "https://members.example/"
    assert http.get("/dev/sign-in").status_code == http.get("/dev/sign-in/ana").status_code == 404
