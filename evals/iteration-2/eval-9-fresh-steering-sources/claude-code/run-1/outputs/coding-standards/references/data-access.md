# Data access

SQLAlchemy 2.0, psycopg 3 and Alembic against Postgres in `backend/`. For the routes that use the session see `references/api-standards.md`.

| ID | Impact | Rule |
|---|---|---|
| `data-psycopg3-url` | HIGH | Use the `postgresql+psycopg://` URL. |
| `data-declarative-2` | HIGH | Declare models with `DeclarativeBase`, `Mapped` and `mapped_column`. |
| `data-session-per-request` | HIGH | Open one `Session` for each request in a `yield` dependency. |
| `data-eager-loading` | HIGH | Load a relationship that you read for each row with `selectinload` or `joinedload`. |
| `data-alembic-review` | HIGH | Review each migration that `alembic revision --autogenerate` writes. |
| `data-select-statement` | MEDIUM | Query with `select()` and `session.scalars()`, not with `session.query()`. |
| `data-transaction-block` | MEDIUM | Write inside `with session.begin():` so that the unit commits or rolls back as one. |
| `data-naming-convention` | MEDIUM | Set a `naming_convention` on the `MetaData` before the first migration. |

## `data-psycopg3-url`: Use the `postgresql+psycopg://` URL.

**Impact:** HIGH. The plain `postgresql://` URL loads `psycopg2`. The manifest has `psycopg` 3 only, so the engine fails to import its driver.

**Evidence:** `backend/pyproject.toml:9`, user, 2026-12-16, https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#module-sqlalchemy.dialects.postgresql.psycopg

**Incorrect (loads psycopg2):**

```python
engine = create_engine("postgresql://user:password@localhost/bookings")
```

**Correct (psycopg 3):**

```python
engine = create_engine("postgresql+psycopg://user:password@localhost/bookings")
```

## `data-declarative-2`: Declare models with `DeclarativeBase`, `Mapped` and `mapped_column`.

**Impact:** HIGH. `declarative_base()` and untyped `Column(...)` are the 1.x style. The 2.0 form types the attributes for the type checker and sets nullability from the annotation.

**Evidence:** user, 2026-12-16, https://docs.sqlalchemy.org/en/20/orm/quickstart.html

**Incorrect (1.x style):**

```python
Base = declarative_base()

class Booking(Base):
    __tablename__ = "booking"
    id = Column(Integer, primary_key=True)
    note = Column(String, nullable=True)
```

**Correct (the form of the docs):**

```python
class Base(DeclarativeBase):
    pass

class Booking(Base):
    __tablename__ = "booking"
    id: Mapped[int] = mapped_column(primary_key=True)
    note: Mapped[Optional[str]]
```

## `data-session-per-request`: Open one `Session` for each request in a `yield` dependency.

**Impact:** HIGH. A Session is not safe to share between threads, and the threadpool of FastAPI runs `def` routes in parallel. A module-level session mixes the state of two requests.

**Evidence:** user, 2026-12-16, https://docs.sqlalchemy.org/en/20/orm/session_basics.html, https://fastapi.tiangolo.com/tutorial/sql-databases/

**Incorrect (a global session):**

```python
session = Session(engine)

@router.get("/bookings")
def list_bookings():
    return session.scalars(select(Booking)).all()
```

**Correct (a new Session for each request, closed in the context manager):**

```python
def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]
```

## `data-eager-loading`: Load a relationship that you read for each row with `selectinload` or `joinedload`.

**Impact:** HIGH. Relationships load lazily by default. A list of N bookings that reads `booking.guest` issues N+1 SELECT statements.

**Evidence:** user, 2026-12-16, https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html

**Incorrect (lazy load in a loop):**

```python
bookings = session.scalars(select(Booking).where(Booking.day == day)).all()
names = [b.guest.name for b in bookings]  # one SELECT for each booking
```

**Correct (one extra SELECT with IN; `joinedload` suits a many-to-one; for a collection, `joinedload` needs `.unique()` on the result):**

```python
stmt = select(Booking).where(Booking.day == day).options(selectinload(Booking.guest))
bookings = session.scalars(stmt).all()
```

## `data-alembic-review`: Review each migration that `alembic revision --autogenerate` writes.

**Impact:** HIGH. The Alembic docs call autogenerate output a candidate migration. It does not detect a table or column rename (it writes a drop and an add, and the data is lost) or an anonymous constraint.

**Evidence:** user, 2026-12-16, https://alembic.sqlalchemy.org/en/latest/autogenerate.html. The docs read are those of 1.20.1. The pages for 1.15 returned 404.

**Incorrect (run without a read):**

```bash
alembic revision --autogenerate -m "rename guests" && alembic upgrade head
```

**Correct (set `target_metadata = Base.metadata` in `env.py`, read the script, edit it, then upgrade):**

```bash
alembic revision --autogenerate -m "rename guests"
# read and correct migrations/versions/<id>_rename_guests.py
alembic upgrade head
```

## `data-select-statement`: Query with `select()` and `session.scalars()`, not with `session.query()`.

**Impact:** MEDIUM. The 2.0 docs and the quickstart use `select()`. `Session.query()` is a legacy API that stays, so both run, but one style in the repository is easier to read.

**Evidence:** user, 2026-12-16, https://docs.sqlalchemy.org/en/20/orm/quickstart.html, https://docs.sqlalchemy.org/en/20/changelog/migration_20.html

**Incorrect (legacy):**

```python
session.query(Booking).filter(Booking.day == day).all()
```

**Correct (the form of the docs):**

```python
session.scalars(select(Booking).where(Booking.day == day)).all()
```

## `data-transaction-block`: Write inside `with session.begin():` so that the unit commits or rolls back as one.

**Impact:** MEDIUM. A forgotten `commit()` loses the write, and a half-finished unit stays in the session after an error.

**Evidence:** user, 2026-12-16, https://docs.sqlalchemy.org/en/20/orm/session_basics.html

**Incorrect (manual commit between steps):**

```python
session.add(booking)
session.commit()
session.add(reminder)
session.commit()
```

**Correct (commit on success, roll back on an exception):**

```python
with session.begin():
    session.add(booking)
    session.add(reminder)
```

## `data-naming-convention`: Set a `naming_convention` on the `MetaData` before the first migration.

**Impact:** MEDIUM. An unnamed constraint gets a name from the database, so a migration has no stable name to refer to. The Alembic docs also list anonymous constraints as a change that autogenerate does not detect.

**Evidence:** user, 2026-12-16, https://alembic.sqlalchemy.org/en/latest/naming.html. The docs read are those of 1.20.1. The pages for 1.15 returned 404.

**Incorrect (no convention):**

```python
class Base(DeclarativeBase):
    pass
```

**Correct (the convention of the docs):**

```python
class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    })
```

## Open

- The rule that prevents a double booking (a unique constraint, a capacity per time slot, a lock): not decided. It shapes the schema most.
- The time zone of a booking and the type of the column (`timestamptz` or a date and a time): not decided.
- Sync or async engine: the manifest supports both. No code exists.
