from sqlalchemy.orm import Session

from .models import Member


def find(session: Session, member_id: int) -> Member | None:
    return session.query(Member).get(member_id)


def deactivate(session: Session, member_id: int) -> None:
    """Members are never deleted: the loan history keeps their id."""
    member = find(session, member_id)
    if member is not None:
        member.active = False
