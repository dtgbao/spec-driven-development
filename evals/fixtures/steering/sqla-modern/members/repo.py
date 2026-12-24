from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Member


def find(session: Session, member_id: int) -> Member | None:
    return session.get(Member, member_id)


def by_email(session: Session, email: str) -> Member | None:
    return session.scalars(select(Member).where(Member.email == email)).first()


def deactivate(session: Session, member_id: int) -> None:
    """Members are never deleted: the loan history keeps their id."""
    member = find(session, member_id)
    if member is not None:
        member.active = False
