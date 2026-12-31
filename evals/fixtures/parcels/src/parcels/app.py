import json
from urllib.parse import parse_qs, urlsplit

from . import config, store


def reply(status, body):
    return status, "application/json", json.dumps(body).encode()


def handle(db, method, target, token=None, body=b""):
    """One request. Returns the status, the content type and the body."""
    url = urlsplit(target)
    query = {k: v[0] for k, v in parse_qs(url.query).items()}
    member = store.member_of(db, token)
    if member is None:
        return reply(401, {"error": "sign in first"})
    parts = url.path.strip("/").split("/")
    if method == "GET" and parts == ["parcels"]:
        return reply(200, [dict(p) for p in store.list_parcels(db, member, query.get("sort"))])
    if method == "GET" and parts == ["labels"]:
        path = config.LABELS / query.get("file", "")
        if not path.is_file():
            return reply(404, {"error": "no label"})
        return 200, "text/plain", path.read_bytes()
    if len(parts) == 2 and parts[0] == "parcels" and parts[1].isdigit():
        if method == "GET":
            parcel = store.get_parcel(db, int(parts[1]))
            return reply(200, dict(parcel)) if parcel else reply(404, {"error": "no parcel"})
        if method == "PUT":
            address = json.loads(body)["address"]
            if store.change_address(db, int(parts[1]), member, address):
                return reply(200, {"address": address})
    return reply(404, {"error": "not found"})
