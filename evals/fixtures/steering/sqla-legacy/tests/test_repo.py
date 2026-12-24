from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from members.models import Base, Member
from members.repo import deactivate, find


def test_deactivate_keeps_the_row():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(Member(id=1, email="a@example.invalid"))
        s.commit()
        deactivate(s, 1)
        assert find(s, 1).active is False
