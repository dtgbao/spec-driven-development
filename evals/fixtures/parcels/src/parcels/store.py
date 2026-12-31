import sqlite3

SCHEMA = """
CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE sessions (token TEXT PRIMARY KEY, member_id INTEGER NOT NULL REFERENCES members (id));
CREATE TABLE parcels (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members (id),
    address TEXT NOT NULL,
    weight INTEGER NOT NULL
);
"""
SORTS = {"newest": "id DESC", "oldest": "id", "heaviest": "weight DESC"}


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db


def member_of(db, token):
    row = db.execute("SELECT member_id FROM sessions WHERE token = ?", (token,)).fetchone()
    return row["member_id"] if row else None


def list_parcels(db, member_id, sort):
    order = SORTS.get(sort, SORTS["newest"])
    return db.execute(f"SELECT * FROM parcels WHERE member_id = ? ORDER BY {order}", (member_id,)).fetchall()


def get_parcel(db, parcel_id):
    return db.execute("SELECT * FROM parcels WHERE id = ?", (parcel_id,)).fetchone()


def change_address(db, parcel_id, member_id, address):
    done = db.execute(
        "UPDATE parcels SET address = ? WHERE id = ? AND member_id = ?", (address, parcel_id, member_id)
    )
    db.commit()
    return done.rowcount == 1
