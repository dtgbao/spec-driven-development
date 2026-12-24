import secrets

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import GuestSession


def guest_session(request: Request, response: Response, db: Session = Depends(get_db)) -> GuestSession:
    sid = request.cookies.get("session_id")
    guest = db.get(GuestSession, sid) if sid else None
    if guest is None:
        guest = GuestSession(id=secrets.token_urlsafe(32))
        db.add(guest)
        db.commit()
        response.set_cookie("session_id", guest.id, httponly=True, samesite="lax")
    return guest
