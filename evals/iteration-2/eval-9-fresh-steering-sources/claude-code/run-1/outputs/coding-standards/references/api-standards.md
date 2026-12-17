# API standards

Routes and models of the FastAPI API in `backend/`. For the session of the database see `references/data-access.md`. For errors see `references/error-handling.md`.

| ID | Impact | Rule |
|---|---|---|
| `api-separate-models` | HIGH | Declare one model for input and one for output, and return the output model. |
| `api-pydantic-v2` | HIGH | Use the Pydantic v2 API: `model_config`, `field_validator`, `model_validate`, `model_dump`. |
| `api-no-blocking-in-async` | HIGH | Declare a path operation with `def` when it calls blocking code. Never block inside `async def`. |
| `api-annotated-params` | MEDIUM | Declare `Depends` and `Query` with `Annotated`. |
| `api-lifespan` | MEDIUM | Run startup and shutdown code in a `lifespan` handler. Do not use `on_event`. |
| `api-router-per-resource` | MEDIUM | Put the routes of one resource in one `APIRouter` module with a prefix and tags. |
| `api-explicit-status-code` | MEDIUM | Set `status_code` on a route that does not answer 200. |

## `api-separate-models`: Declare one model for input and one for output, and return the output model.

**Impact:** HIGH. One model for both directions returns each field that the client sent or that the table holds, for example the contact data of a guest or an internal note of the staff.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/tutorial/response-model/

**Incorrect (the input model is the response):**

```python
@router.post("/bookings")
def create_booking(booking: BookingIn) -> BookingIn:
    ...
```

**Correct (the form of the docs: a response type or `response_model` filters the output):**

```python
@router.post("/bookings", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(booking: BookingIn, session: SessionDep):
    ...
```

## `api-pydantic-v2`: Use the Pydantic v2 API: `model_config`, `field_validator`, `model_validate`, `model_dump`.

**Impact:** HIGH. Code and tutorials from v1 use forms that the migration guide deprecates or renames. `BaseSettings` is not in `pydantic` at all (see `config-pydantic-settings-package`).

**Evidence:** user, 2026-12-16, https://pydantic.dev/docs/validation/2.11/get-started/migration/, https://pydantic.dev/docs/validation/2.11/concepts/models/

**Incorrect (v1 forms):**

```python
class BookingOut(BaseModel):
    class Config:
        orm_mode = True

    @validator("guests")
    def check_guests(cls, v): ...

booking.dict()
BookingOut.from_orm(row)
```

**Correct (v2 forms; `from_attributes` builds the model from a SQLAlchemy object):**

```python
class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    @field_validator("guests")
    @classmethod
    def check_guests(cls, v): ...

booking.model_dump()
BookingOut.model_validate(row)
```

## `api-no-blocking-in-async`: Declare a path operation with `def` when it calls blocking code. Never block inside `async def`.

**Impact:** HIGH. A blocking call in `async def` stops the event loop, and each other request waits. FastAPI runs a `def` path operation in a threadpool.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/async/

**Incorrect (a blocking Session call in `async def`):**

```python
@router.get("/bookings")
async def list_bookings(session: SessionDep):
    return session.scalars(select(Booking)).all()
```

**Correct (`def` for a sync Session; `async def` only when the call has `await`):**

```python
@router.get("/bookings")
def list_bookings(session: SessionDep):
    return session.scalars(select(Booking)).all()
```

## `api-annotated-params`: Declare `Depends` and `Query` with `Annotated`.

**Impact:** MEDIUM. The docs recommend `Annotated` since FastAPI 0.95.0 and call the default-value form old. An alias such as `SessionDep` is reused in each route.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/tutorial/dependencies/, https://fastapi.tiangolo.com/tutorial/query-params-str-validations/

**Incorrect (the old form):**

```python
def list_bookings(day: str | None = Query(default=None, max_length=10),
                  session: Session = Depends(get_session)): ...
```

**Correct (the form of the docs):**

```python
SessionDep = Annotated[Session, Depends(get_session)]

def list_bookings(session: SessionDep,
                  day: Annotated[str | None, Query(max_length=10)] = None): ...
```

## `api-lifespan`: Run startup and shutdown code in a `lifespan` handler. Do not use `on_event`.

**Impact:** MEDIUM. The docs call `@app.on_event("startup")` and `("shutdown")` deprecated. If a `lifespan` handler is set, FastAPI skips them.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/advanced/events/

**Incorrect (deprecated):**

```python
@app.on_event("startup")
async def startup(): ...
```

**Correct (the form of the docs):**

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    ...  # startup
    yield
    ...  # shutdown

app = FastAPI(lifespan=lifespan)
```

## `api-router-per-resource`: Put the routes of one resource in one `APIRouter` module with a prefix and tags.

**Impact:** MEDIUM. All routes on `app` in `main.py` grow into one file, and the OpenAPI page loses its groups.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/tutorial/bigger-applications/

**Incorrect (all routes in `main.py`):**

```python
app = FastAPI()

@app.get("/bookings")
def list_bookings(): ...
```

**Correct (a `routers/` module, included in the app):**

```python
# routers/bookings.py
router = APIRouter(prefix="/bookings", tags=["bookings"])

@router.get("/")
def list_bookings(): ...

# main.py
app.include_router(bookings.router)
```

## `api-explicit-status-code`: Set `status_code` on a route that does not answer 200.

**Impact:** MEDIUM. A create route that answers 200 hides the difference from a read, and the OpenAPI schema shows the wrong code.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/tutorial/path-operation-configuration/

**Incorrect (a create with the default status):**

```python
@router.post("/")
def create_booking(booking: BookingIn): ...
```

**Correct (the constant of `fastapi.status`):**

```python
@router.post("/", status_code=status.HTTP_201_CREATED)
def create_booking(booking: BookingIn): ...
```

## Open

- API versions in the path, pagination of the list of a day, and the error body: not decided.
- The package layout of `backend/` (the docs show `app/main.py`, `app/routers/`, `app/dependencies.py`): not decided. No code exists.
- Sync or async SQLAlchemy: the manifest has `psycopg[binary]`, which supports both. `api-no-blocking-in-async` holds for each choice.
- The FastAPI docs have no version selector. The pages cited here use forms that exist in 0.115.12 (`Annotated`, `lifespan`, `response_model`). Do not copy newer options, for example `scope=` in `Depends`, without a check of the changelog.
