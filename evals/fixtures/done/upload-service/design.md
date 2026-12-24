# Design Document: upload-service

## Overview

A new module `expenses.upload` stores a receipt file with the provider of the deployment. It reuses `content_type`, `safe_name`, `retry` and `AppError`. `load_settings` reads the upload settings at the start, and one adapter for each provider hides the SDK fake.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Provider calls | Adapter pattern: `S3Store` and `GcsStore` give one `put_new` | The fakes are third-party classes with incompatible interfaces. Cost: one small class for each provider (2.3, 12.1) |
| Error mapping | Adapters give a status or a timeout to one function `failure` | One owner of the temporary and permanent rule (12.1) |
| Key | Made one time for each upload, before the first try | Each try writes the same key, so a retry never stores a second copy |
| No overwrite | `IfNoneMatch="*"` on S3, `if_generation_match=0` on GCS | A present key gives 412, a permanent failure (4.1) |
| 412 on a retry | Permanent `UploadError`, with no read back of the key | A timeout can follow a stored write. The caller can upload again; no file is lost or replaced (4.1, 11.1) |
| Check order | Empty, size, type, name | 6.3, 7.4 and 8.3 select the error of the first failed check |
| Settings | New `UploadSettings` in `Settings.upload`, default `None` | `Settings("url", "token")` in `tests/test_rates.py:14` stays valid |
| GCS credentials | Parsed to a dict in `load_settings` | Invalid JSON stops the start (17.1) |

---

## Architecture

The change is a new module `src/expenses/upload.py`, a new error class and new settings.

```mermaid
sequenceDiagram
    participant C as Caller
    participant U as Uploader
    participant R as retry
    participant A as S3Store or GcsStore
    participant F as SDK fake
    C->>U: upload(name, data)
    U->>U: checks, content_type, key
    U->>R: retry(put_new)
    loop up to 3 tries
        R->>A: put_new(key, data, kind)
        A->>F: put with no-overwrite precondition
        F-->>A: ok, or SDK error, or TimeoutError
        A-->>R: None, or UploadError from failure
    end
    R-->>U: None, or the last UploadError
    U-->>C: UploadResult, or UploadError
```

### Systems Touched

| System | File | Change |
|--------|------|--------|
| Upload service | `src/expenses/upload.py` | New module |
| Errors | `src/expenses/errors.py:26` | New `UploadError`, code `upload` |
| Exports | `src/expenses/__init__.py:1` | Export `UploadError` |
| Settings | `src/expenses/config.py:8` | New `UploadSettings`, new field `Settings.upload` |
| Settings load | `src/expenses/config.py:22` | Reads and checks the upload settings |
| Retry | `src/expenses/retry.py:11` | None. `Uploader` calls it with 3 tries |
| File checks | `src/expenses/files.py:13` | None. `Uploader` calls `content_type` and `safe_name` |
| Rates | `src/expenses/rates.py:14` | None. It reads `rates_url`, `rates_token` and `base_currency` only |
| S3 fake | `src/cloudsdk/s3.py:27` | None. `S3Store` calls `put_object` |
| GCS fake | `src/cloudsdk/gcs.py:43` | None. `GcsStore` calls `upload_from_string` |
| Config tests | `tests/test_config.py:6` | `ENV` gains the S3 upload settings |
| Rate tests | `tests/test_rates.py:14` | None. Builds `Settings` with two positional values |
| Upload tests | `tests/test_upload.py` | New file |

### Alternatives Considered

#### Shape A: One adapter for each provider (selected)

```python
class Store(Protocol):
    def put_new(self, key: str, data: bytes, content_type: str) -> None: ...

class S3Store:
    def __init__(self, client: s3.S3Client, bucket: str) -> None: ...
class GcsStore:
    def __init__(self, client: gcs.Client, bucket: str) -> None: ...

def make_store(settings: UploadSettings) -> Store: ...

class Uploader:
    def __init__(self, store: Store, *, new_id: Callable[[], str] = ..., sleep: Callable[[float], None] = time.sleep) -> None: ...
    def upload(self, name: str, data: bytes) -> UploadResult: ...
```

#### Shape B: One uploader with a branch for each provider

```python
class Uploader:
    def __init__(self, settings: UploadSettings, client: s3.S3Client | gcs.Client) -> None: ...
    def upload(self, name: str, data: bytes) -> UploadResult: ...
    # if settings.provider == "s3": put_object ... elif "gcs": upload_from_string ...
    # and a second branch to read the status of each SDK error
```

**Reason:** Shape B has the provider branch in two places of `Uploader`, so Azure changes the upload logic. In Shape A, Azure adds one adapter and one line in `STORES`.

---

## Components and Interfaces

### `UploadError(AppError)`

New class in `errors.py` with `code = "upload"`. The caller reads `retryable`.

### `UploadResult`

```python
@dataclass(frozen=True)
class UploadResult:
    key: str           # receipts/<32 lowercase hex>/<safe_name>
    content_type: str  # image/png, image/jpeg or application/pdf
    size: int          # the number of bytes
```

### `Uploader.upload(name: str, data: bytes) -> UploadResult`

The one call of the caller. It checks the file, makes the key, and stores the file with retries.

```python
MAX_BYTES = 10_000_000

def upload(self, name: str, data: bytes) -> UploadResult:
    if not data:
        raise ValidationError("the file is empty")
    if len(data) > MAX_BYTES:
        raise ValidationError(f"the file is larger than {MAX_BYTES} bytes")
    kind = content_type(data)                       # ValidationError: not a PNG, JPEG or PDF
    key = f"receipts/{self._new_id()}/{safe_name(name)}"  # ValidationError: no usable name
    retry(lambda: self._store.put_new(key, data, kind), sleep=self._sleep)
    return UploadResult(key, kind, len(data))
```

`new_id` defaults to `lambda: uuid.uuid4().hex`. `sleep` goes to `retry`, so tests do not wait.

**Raises:** `ValidationError` before any try. `UploadError` from the last try.

### `Store.put_new(key: str, data: bytes, content_type: str) -> None`

Stores the bytes under a free key in the bucket of the adapter. Raises only `UploadError`.

| Adapter | SDK call | Status of an SDK error |
|---------|----------|------------------------|
| `S3Store` | `put_object` with `IfNoneMatch="*"` and `ContentType` | `e.response["ResponseMetadata"]["HTTPStatusCode"]` |
| `GcsStore` | `bucket(b).blob(key).upload_from_string` with `if_generation_match=0` | `e.code`, also for a status with no class |

Each adapter catches `TimeoutError` and its SDK error, and raises `failure(status) from e`. The adapter keeps its client in the public attribute `client`.

### `failure(status: int | None) -> UploadError`

One function in `upload.py`. `None` means a timeout.

```python
def failure(status: int | None) -> UploadError:
    if status is None:
        return UploadError("upload failed (temporary): timeout", retryable=True)
    if status == 429 or 500 <= status <= 599:
        return UploadError(f"upload failed (temporary): status {status}", retryable=True)
    return UploadError(f"upload failed (permanent): status {status}")
```

### `make_store(settings: UploadSettings) -> Store`

Builds the SDK fake and the adapter of `settings.provider`. The providers are listed in one place.

```python
STORES: dict[str, Callable[[UploadSettings], Store]] = {
    "s3": lambda s: S3Store(s3.S3Client(aws_access_key_id=s.aws_access_key_id,
                                        aws_secret_access_key=s.aws_secret_access_key,
                                        region_name=s.aws_region), s.bucket),
    "gcs": lambda s: GcsStore(gcs.Client(project=s.gcs_project, credentials=s.gcs_credentials), s.bucket),
}

def make_store(settings: UploadSettings) -> Store:
    return STORES[settings.provider](settings)
```

The app builds `Uploader(make_store(settings.upload))` one time at the start.

---

## Settings Load

### Reading the Upload Settings

`load_settings` reads the rate settings as today, then the upload settings:

1. Read `UPLOAD_PROVIDER` with `required`
2. If the value is not in `PROVIDER_SETTINGS`, raise `ConfigError`
3. Read `UPLOAD_BUCKET` with `required`
4. Read each name of `PROVIDER_SETTINGS[provider]` with `required`
5. For `gcs`, parse `GCS_CREDENTIALS` with `json.loads`:
   - If it fails or the result is not a dict, raise `ConfigError`
6. Return `Settings` with `upload=UploadSettings(...)`

`PROVIDER_SETTINGS` in `config.py` maps `s3` to the three `AWS_` names and `gcs` to the two `GCS_` names.

---

## Data Models

`config.py` gets a new frozen type, and `Settings` gets one new field at the end.

```python
@dataclass(frozen=True)
class UploadSettings:
    provider: str                       # "s3" or "gcs"
    bucket: str
    aws_access_key_id: str = ""
    aws_secret_access_key: str = field(default="", repr=False)
    aws_region: str = ""
    gcs_project: str = ""
    gcs_credentials: dict = field(default_factory=dict, repr=False, hash=False)

@dataclass(frozen=True)
class Settings:
    rates_url: str
    rates_token: str = field(repr=False)
    base_currency: str = "EUR"
    upload: UploadSettings | None = None  # new; load_settings always sets it
```

---

## Error Handling

| Condition | Guard | Error message |
|-----------|-------|---------------|
| Empty file | `not data` | `ValidationError`: `"the file is empty"` |
| File too large | `len(data) > MAX_BYTES` | `ValidationError`: `"the file is larger than 10000000 bytes"` |
| Not a receipt type | `content_type` | `ValidationError`: `"the file is not a PNG, JPEG or PDF"` |
| No usable name | `safe_name` | `ValidationError`: `"the file has no usable name"` |
| Timeout on the last try | `TimeoutError` in the adapter | `UploadError`, retryable: `"upload failed (temporary): timeout"` |
| 429 or 5xx on the last try | `failure` | `UploadError`, retryable: `"upload failed (temporary): status {code}"` |
| Other status, also 412 for a present key | `failure` | `UploadError`, not retryable: `"upload failed (permanent): status {code}"` |
| Provider missing or blank | `required` | `ConfigError`: `"missing setting: UPLOAD_PROVIDER"` |
| Provider unknown | `provider not in PROVIDER_SETTINGS` | `ConfigError`: `"unknown upload provider: {value}"` |
| Bucket or provider setting missing | `required` | `ConfigError`: `"missing setting: {name}"` |
| GCS credentials not a JSON object | `json.loads` fails or gives no dict | `ConfigError`: `"invalid setting: GCS_CREDENTIALS"` |

---

## Testing Strategy

A new file `tests/test_upload.py` tests the upload, and `tests/test_config.py` gains the settings cases. Shared setup:

- **s3 fake**: `S3Client` with key `id`, secret `secret`, region `eu-west-1`
- **gcs fake**: `gcs.Client` with project `p` and empty credentials
- **store**: `S3Store` or `GcsStore` on its fake, bucket `receipts-b`. "Each provider" runs a case on both with `subTest`
- **uploader**: `Uploader` on the store, with a no-op `sleep`
- **fixed id**: a `new_id` that always gives `0123456789abcdef0123456789abcdef`
- **PNG**: the 8-byte PNG signature and 10 bytes `x`, 18 bytes
- **JPEG3**: the 3 bytes `ff d8 ff`
- **PDF_MAX**: `%PDF-` and zeros, 10,000,000 bytes
- **BIG**: `%PDF-` and zeros, 10,000,001 bytes
- **BIG_EXE**: `MZ` and zeros, 10,000,001 bytes
- **EXE**: the bytes `MZ program`
- **faults**: the `faults` list of the fake. "N faults left" is its length after the call
- **S3_ENV**: `ENV` of `test_config.py` and `UPLOAD_PROVIDER` `s3`, `UPLOAD_BUCKET` `receipts-b`, `AWS_ACCESS_KEY_ID` `id`, `AWS_SECRET_ACCESS_KEY` `secret-1`, `AWS_REGION` `eu-west-1`
- **GCS_ENV**: `ENV` and `UPLOAD_PROVIDER` `gcs`, `UPLOAD_BUCKET` `receipts-b`, `GCS_PROJECT` `p`, `GCS_CREDENTIALS` the text `{"key": "secret-2"}`

### Seams

- **S1** (small): `Uploader.upload` on `S3Store` and `GcsStore` with the real in-memory fakes. Catches: check order, key form, retry count, error mapping. Misses: the settings.
- **S2** (small): `load_settings`. Catches: missing, unknown and invalid settings, the hidden secrets. Misses: the upload.
- **S3** (small): `make_store` with an `UploadSettings`. Catches: a wrong provider or bucket in the wiring. Misses: the upload rules.
- **S4** (small): `Rates.rate` with a `Settings` built by hand, as in `tests/test_rates.py`. Catches: a broken `Settings` constructor. Misses: the upload.

### Unit Tests

Test one upload through `Uploader` (S1), for each provider:

- **TC-1**: Upload `taxi.png` with PNG → content type `image/png`, size 18 (1.1)
- **TC-2**: Upload `max.pdf` with PDF_MAX → stored, size 10000000 (1.2)
- **TC-3**: Upload `a.jpg` with JPEG3 → content type `image/jpeg`, size 3 (1.3)
- **TC-4**: Upload `taxi.png` with PNG → the fake has the PNG bytes and `image/png` under the returned key (1.4)
- **TC-5**: Upload `../scans/taxi März.pdf` with a PDF and the fixed id → key `receipts/0123456789abcdef0123456789abcdef/taxi-M-rz.pdf` (3.3)
- **TC-6**: Upload `taxi.pdf` with the default id → key matches `^receipts/[0-9a-f]{32}/taxi.pdf$` (3.3)
- **TC-7**: Upload an empty file `a.pdf` → `ValidationError` `the file is empty`, not the type error (5.1, 7.4)
- **TC-8**: Upload an empty file with faults `timeout` → 1 fault left, and the fake has no object (5.2)
- **TC-9**: Upload `big.pdf` with BIG → `ValidationError` `the file is larger than 10000000 bytes` (6.1)
- **TC-10**: Upload BIG with faults `timeout` → 1 fault left, and the fake has no object (6.2)
- **TC-11**: Upload `big.pdf` with BIG_EXE → `the file is larger than 10000000 bytes` (6.3)
- **TC-12**: Upload `a.png` with EXE → `ValidationError` `the file is not a PNG, JPEG or PDF` (7.1)
- **TC-13**: Upload `receipt.pdf` with EXE → `the file is not a PNG, JPEG or PDF` (7.2)
- **TC-14**: Upload EXE with faults `timeout` → 1 fault left, and the fake has no object (7.3)
- **TC-15**: Upload `...` with PNG → `ValidationError` `the file has no usable name` (8.1)
- **TC-16**: Upload `...` with PNG and faults `timeout` → 1 fault left, and the fake has no object (8.2)
- **TC-17**: Upload `...` with EXE → `the file is not a PNG, JPEG or PDF` (8.3)

Test one settings load through `load_settings` (S2):

- **TC-18**: Load S3_ENV, which has no `GCS_` setting → `UploadSettings` with `s3`, `receipts-b`, `id`, `secret-1`, `eu-west-1` (13.1, 13.2)
- **TC-19**: Load GCS_ENV, which has no `AWS_` setting → `UploadSettings` with `gcs`, `receipts-b`, `p`, credentials dict `key` `secret-2` (13.1, 13.3)
- **TC-20**: Load S3_ENV → the repr has no `secret-1` (13.4)
- **TC-21**: Load GCS_ENV → the repr has no `secret-2` (13.4)

### Integration Tests

Test the wiring from settings to the fake through `make_store` (S3) and `Uploader` (S1):

- **TC-22**: Load S3_ENV, make the store, upload `taxi.png` → the S3 fake has the key in bucket `receipts-b` (2.1)
- **TC-23**: Load GCS_ENV, make the store, upload `taxi.png` → the GCS fake has the key in bucket `receipts-b` (2.2)
- **TC-24**: Upload `taxi.png` with PNG and the fixed id on S3 and on GCS → two equal `UploadResult` values (2.3)
- **TC-25**: Upload two PDFs as `taxi.pdf` with the default id → two different keys (3.1)
- **TC-26**: Upload PDF bytes A, then PDF bytes B, both as `taxi.pdf` → the fake has A and B under their keys (3.2)

Test the present rate code through `Rates.rate` with a `Settings` built by hand (S4):

- **TC-27**: Build `Settings` with only the rate URL and token, then get the USD rate after one 503 → 0.92 after 2 calls, as before (13.1)

### Edge Cases

Test the failures of the provider through `Uploader` (S1), for each provider:

- **TC-28**: With the fixed id, upload `taxi.pdf` two times → second upload gives "upload failed (permanent): status 412", not retryable (4.1)
- **TC-29**: With the fixed id, upload bytes A, then bytes B as `taxi.pdf` → the fake keeps bytes A (4.2)
- **TC-53**: With the fixed id, the fake has bytes A under the key, and faults `timeout` → "upload failed (permanent): status 412", and 0 faults left (4.1, 11.1)
- **TC-30**: Faults 503, 503 → stored, and 0 faults left (9.1)
- **TC-31**: Faults one of `timeout`, 429, 500, 503 → stored, and 0 faults left (9.2)
- **TC-32**: GCS faults 502 → stored, and 0 faults left (9.3)
- **TC-33**: Faults 503, 503, 503, 503 → `UploadError` that is retryable (10.1)
- **TC-34**: Faults 503, 503, `timeout` → "upload failed (temporary): timeout" (10.2)
- **TC-35**: Faults `timeout`, `timeout`, 503 → "upload failed (temporary): status 503" (10.2)
- **TC-36**: Faults 503, 503, 503, 503 → `UploadError`, and 1 fault left (10.3)
- **TC-37**: Faults 503, 503, 503 → the fake has no object (10.3)
- **TC-38**: Faults 403 → `UploadError` that is not retryable (11.1)
- **TC-39**: Faults 403 → "upload failed (permanent): status 403" (11.2)
- **TC-40**: Faults 403, 503 → `UploadError`, 1 fault left, and the fake has no object (11.3)
- **TC-41**: Faults 503, 403, 503 → "upload failed (permanent): status 403", and 1 fault left (11.4)
- **TC-42**: Faults one of `timeout`, 403, or 503 three times, on S3 and GCS → equal code, message and `retryable` (12.1)
- **TC-43**: Faults of one value three times, for 400, 403, 404, 429, 500, 502 and `timeout` → only `UploadError` reaches the test (12.2)

Test the refused settings through `load_settings` (S2):

- **TC-44**: Load S3_ENV with no `UPLOAD_PROVIDER` → `ConfigError` `missing setting: UPLOAD_PROVIDER` (14.1, 14.2)
- **TC-45**: Load S3_ENV with `UPLOAD_PROVIDER` two spaces → `missing setting: UPLOAD_PROVIDER` (14.1, 14.2)
- **TC-46**: Load S3_ENV with `UPLOAD_PROVIDER` `azure` → `ConfigError` `unknown upload provider: azure` (15.1, 15.2)
- **TC-47**: Load `ENV` with only `UPLOAD_PROVIDER` `azure` → `unknown upload provider: azure` (15.3)
- **TC-48**: Load S3_ENV with no `AWS_REGION` → `ConfigError` `missing setting: AWS_REGION` (16.1, 16.2)
- **TC-49**: Load GCS_ENV with `GCS_PROJECT` blank → `missing setting: GCS_PROJECT` (16.1, 16.2)
- **TC-50**: Load S3_ENV with no `UPLOAD_BUCKET` → `missing setting: UPLOAD_BUCKET` (16.1, 16.2)
- **TC-51**: Load GCS_ENV with `GCS_CREDENTIALS` the text `{` → `ConfigError` `invalid setting: GCS_CREDENTIALS` (17.1, 17.2)
- **TC-52**: Load GCS_ENV with `GCS_CREDENTIALS` the text `[]` → `invalid setting: GCS_CREDENTIALS` (17.1, 17.2)

### Blast Radius

**Safety fact:** A `Settings` with only the rate URL and token still builds, so `Rates` works as before.

**Proof:** TC-27

| Code | What can break |
|------|----------------|
| `tests/test_config.py:6` | `ENV` has no upload settings, so `load_settings` refuses it until `ENV` gains them |
| `tests/test_rates.py:14` | A new field with no default breaks the positional `Settings` call |
| `src/expenses/config.py:24` | A deployment with no upload settings no longer starts |

---

## Migration and Compatibility

Each deployment must set `UPLOAD_PROVIDER`, `UPLOAD_BUCKET` and the settings of its provider before the update. The fields of `Settings` keep their order, and `upload` is optional, so present callers of `Settings` do not change.

---

## Correctness Properties

### Property 1: Stored bytes equal the uploaded bytes

For any PNG, JPEG or PDF bytes of 1 to 10,000,000 bytes, the fake has the same bytes under the returned key, and the size is their length.

**Validates: Requirements 1.1, 1.4**

### Property 2: Each upload gets a new key

For any count of uploads with one file name and the default id, all returned keys are different.

**Validates: Requirements 3.1, 3.2**

### Property 3: Only 429 and 5xx are temporary

For any status from 400 to 599, `failure` gives a retryable error exactly when the status is 429 or from 500 to 599.

**Validates: Requirements 9.2, 11.1**
