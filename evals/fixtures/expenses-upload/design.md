# Design Document: upload-service

## Overview

A new `Uploads` service in `src/expenses/uploads.py` checks a receipt and stores it through one `Store` adapter. A new package `src/expenses/storage/` holds the S3 and GCS adapters and the list of known providers. It reuses `retry`, `content_type`, `safe_name` and `load_settings`.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Vendor SDKs with different calls and errors | Adapter: one `Store.put` for each provider | The fakes are third-party classes with an incompatible interface. Cost: one small class for each provider |
| Who knows the settings of a provider | The provider module declares the names. `load_settings` reads them | `config.py` stays the only reader of the environment (dc068c7). A new provider needs no edit of `config.py` (12.1) |
| Who maps a status to `retryable` | `upload_error` in `uploads.py`, one place | Adapters only give the status. A test-only provider gets the same retry rules |
| Key | `<new id>/<safe name>`, the id from `uuid4().hex` | One id for each upload, made before the first attempt. Two uploads get two keys (2.1) |
| Name exists under the key | Conditional write: S3 `IfNoneMatch`, GCS `if_generation_match` | The provider refuses with 412 in one operation. No read before the write (2.3) |
| Check order | Size, then type, then name | Size first gives the error of 4.1 for any large file (4.3) |

---

## Architecture

The change adds the service and the adapters, and extends `load_settings`.

```mermaid
sequenceDiagram
    participant App as expenses app
    participant U as Uploads
    participant R as retry
    participant S as Store adapter
    participant F as cloudsdk fake
    App->>U: upload(name, data)
    U->>U: size, type, key
    U->>R: retry(put)
    R->>S: put(key, data, kind)
    S->>F: conditional write
    F-->>S: ok, or vendor error
    S-->>U: StoreFault(status) on error
    U-->>R: UploadError(retryable)
    U-->>App: key, or AppError
```

### Design Approach

By module: each rule is in the module of its subject, and `src/expenses/` has no layers. The app calls `Uploads`, and `Uploads` calls one `Store`.

### Flows

| Flow | Trigger | Data in | Data out |
|------|---------|---------|----------|
| Upload a receipt | A call of `Uploads.upload` | File name, bytes | The key of the stored file, or an `AppError` |
| Open the upload service | The start of the app | The environment | `Uploads` for the selected provider, or a `ConfigError` |

### Project Files

```diff
!README.md  # names the new modules
```

### Alternatives Considered

#### Shape A: Adapters behind one `Store` (selected)

```python
class Store(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> None: ...

class Provider(Protocol):
    SETTINGS: tuple[str, ...]
    def build(self, values: Mapping[str, str]) -> Store: ...

PROVIDERS: dict[str, Provider] = {"s3": s3, "gcs": gcs}

class Uploads:
    def __init__(self, store: Store, *, new_id: Callable[[], str] = ..., sleep: Callable[[float], None] = ...): ...
    def upload(self, name: str, data: bytes) -> str: ...
```

#### Shape B: One service with a branch for each provider

```python
class Uploads:
    def __init__(self, settings: Settings): ...
    def upload(self, name: str, data: bytes) -> str: ...  # if provider == "s3": ... elif "gcs": ...

@dataclass(frozen=True)
class Settings:
    s3_access_key_id: str = ""   # and one field for each setting of each provider
```

**Reason:** In Shape B, a new provider edits `Uploads`, `Settings` and `load_settings`. So the setting cannot name a provider that is not built in, and 12.1 fails.

---

## Data Models

`Settings` gets two fields with defaults. Direct construction, as in `tests/test_rates.py:14`, keeps working.

```python
@dataclass(frozen=True)
class Settings:
    rates_url: str
    rates_token: str = field(repr=False)
    base_currency: str = "EUR"
    upload_provider: str = ""                                                     # new
    upload_settings: Mapping[str, str] = field(default_factory=dict, repr=False)  # new: holds secrets
```

```python
class UploadError(AppError):  # new, in errors.py
    code = "upload"
```

---

## Upload a receipt

The app gives a file name and its bytes, and the provider has the file under a new key.

### Files

```diff
 src/expenses/
!├── __init__.py    # exports UploadError
!├── errors.py      # UploadError
 ├── files.py       # content_type and safe_name, reused
 ├── retry.py       # reused, with an injected sleep
+├── uploads.py     # Uploads, upload_error
+└── storage/
+    ├── base.py    # Store, Provider, StoreFault
+    ├── s3.py      # S3Store
+    └── gcs.py     # GcsStore
 tests/
+└── test_uploads.py
```

### Call Tree

```diff
+Uploads.upload(name, data)
 ├── content_type(data)
 ├── safe_name(name)
 └── retry(put, sleep)
+    └── Uploads._put(key, data, kind)
+        ├── Store.put(key, data, kind)
+        └── upload_error(status, key)
```

### Implementation

#### `Uploads.upload(name: str, data: bytes) -> str`

In `src/expenses/uploads.py`. It checks the file, makes the key, stores the file once, and returns the key.

```python
MAX_BYTES = 10_000_000

def upload(self, name: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ValidationError(f"the file is larger than {MAX_BYTES} bytes")
    kind = content_type(data)
    key = f"{self._new_id()}/{safe_name(name)}"
    retry(lambda: self._put(key, data, kind), sleep=self._sleep)
    return key

def _put(self, key: str, data: bytes, kind: str) -> None:
    try:
        self._store.put(key, data, kind)
    except StoreFault as e:
        raise upload_error(e.status, key) from e
```

**Raises:** `ValidationError` for size, type or name. `UploadError` for a provider fault.

#### `upload_error(status: int | None, key: str) -> UploadError`

In `src/expenses/uploads.py`. `None` is a timeout.

```python
def upload_error(status: int | None, key: str) -> UploadError:
    if status is None:
        return UploadError("upload failed: timeout", retryable=True)
    if status == 412:
        return UploadError(f"a file exists under key: {key}")
    if status == 429 or 500 <= status <= 599:
        return UploadError(f"upload failed: status {status}", retryable=True)
    return UploadError(f"upload failed: status {status}")
```

#### `Store.put(key: str, data: bytes, content_type: str) -> None`

In `src/expenses/storage/base.py`, with `StoreFault(status: int | None)`. Contract of each adapter:

- Never replace an object. A name that exists gives `StoreFault(412)`.
- A `TimeoutError` gives `StoreFault(None)`.
- A vendor error gives `StoreFault` with its HTTP status. No vendor type leaves the adapter.

#### Provider modules

Each module has these two names. `build` makes the fake client and the adapter.

```python
SETTINGS: tuple[str, ...]
def build(values: Mapping[str, str]) -> Store: ...
```

| Module | `SETTINGS` | Write | Status from |
|--------|-----------|-------|-------------|
| `storage/s3.py` | `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_REGION`, `S3_BUCKET` | `put_object` with `IfNoneMatch="*"` and `ContentType` | `ClientError.response["ResponseMetadata"]["HTTPStatusCode"]` |
| `storage/gcs.py` | `GCS_PROJECT`, `GCS_CREDENTIALS`, `GCS_BUCKET` | `upload_from_string` with `if_generation_match=0` and `content_type` | `GoogleAPICallError.code` |

The adapters are dataclasses `S3Store(client, bucket)` and `GcsStore(client, bucket)`. `GCS_CREDENTIALS` is JSON text. `gcs.build` gives it to the client as a `dict`.

| Failure | Error |
|---------|-------|
| The file is not a PNG, JPEG or PDF | `ValidationError`: `the file is not a PNG, JPEG or PDF`, from `content_type` |
| The name has no usable part | `ValidationError`: `the file has no usable name`, from `safe_name` |

After all retryable attempts fail, `retry` gives the error of the last attempt.

A real provider can store the file on a timeout and give 412 on the next attempt. The service then gives the 412 error and reads nothing back. It never reports unverified bytes as stored.

### Test Cases

A new file `tests/test_uploads.py` with `unittest`. The cases share this data:

- **PNG**: the 8 PNG signature bytes and then `b"0" * 8`.
- **PDF**: `b"%PDF-1.7 receipt"`.
- **s3_uploads**: `Uploads` on `S3Store` with a fresh `S3Client` fake, bucket `receipts`, and a sleep that does nothing.
- **gcs_uploads**: the same on `GcsStore` with a fresh `gcs.Client` fake.
- **fixed_id**: a `new_id` that always returns `id-1`.
- **objects**: the `objects` dict of the fake client of a case.

#### Unit Tests

Test through `Uploads.upload`, with an adapter on a fake client (small):

- **TC-1**: Upload `receipt.png` with PNG on s3_uploads → a key that ends with `/receipt.png` (1.1)
- **TC-2**: Upload `receipt.png` with PNG on s3_uploads → objects under bucket `receipts` and the key hold PNG (1.2)
- **TC-3**: Upload `receipt.pdf` with PDF on gcs_uploads → the stored content type is `application/pdf` (1.3)
- **TC-4**: Upload a JPEG, the bytes `ff d8 ff e0`, on s3_uploads → the stored content type is `image/jpeg` (1.3)
- **TC-5**: Upload a PNG on gcs_uploads → the stored content type is `image/png` (1.3)
- **TC-6**: Look at the parameters of `Uploads.upload` → only `name` and `data`, no provider (1.4)
- **TC-7**: Upload `receipt.png` two times with PNG on s3_uploads → two different keys (2.1)
- **TC-8**: Upload `receipt.png` two times with PNG on s3_uploads → objects has 2 entries (2.2)
- **TC-9**: Upload `receipt.pdf` with bytes `MZ` on s3_uploads → `ValidationError` `the file is not a PNG, JPEG or PDF`, not retryable (5.1, 5.2)
- **TC-42**: Upload `empty.pdf` with no bytes on s3_uploads → `ValidationError` `the file is not a PNG, JPEG or PDF` (5.4)
- **TC-43**: Upload `...` with PNG on s3_uploads → `ValidationError` `the file has no usable name`, not retryable (13.1)
- **TC-44**: Upload `...` with PNG and faults `[503]` on s3_uploads after one stored PNG → objects unchanged, and faults still holds `[503]` (13.2)
- **TC-45**: Upload `...` with bytes `MZ` on s3_uploads → `ValidationError` `the file is not a PNG, JPEG or PDF` (13.3)
- **TC-10**: Upload `a.exe` with bytes `MZ` on s3_uploads after one stored PNG → objects is unchanged and holds 1 entry (5.3)
- **TC-11**: Upload `big.png` with PNG and then zero bytes up to 9,999,999 bytes on s3_uploads → a key, and objects holds the file (3.1)
- **TC-12**: Upload `big.png` of exactly 10,000,000 bytes on s3_uploads → a key, and objects holds the file (3.2)
- **TC-13**: Upload `big.png` of 10,000,001 bytes that starts with PNG → `ValidationError` `the file is larger than 10000000 bytes`, not retryable (4.1)
- **TC-14**: Upload 10,000,001 bytes that starts with PNG, with faults `[503]` on the fake → faults still holds `[503]`, so no call occurred (4.2)
- **TC-15**: Upload 10,000,001 zero bytes → the size error of TC-13, not the type error (4.3)

#### Integration Tests

Test the retries and the faults through `Uploads.upload`, with an adapter on a fake client (small):

- **TC-16**: Fake faults `["timeout"]`, upload PNG on s3_uploads → a key, and objects holds 1 entry (6.1)
- **TC-17**: Fake faults `[429]`, upload PNG on gcs_uploads → a key, and objects holds 1 entry (6.1)
- **TC-18**: Fake faults `[500]`, upload PNG on s3_uploads → a key, and objects holds 1 entry (6.1)
- **TC-19**: Fake faults `[503]`, upload PNG on gcs_uploads → a key, and objects holds 1 entry (6.1)
- **TC-20**: Fake faults `[503, 503, 503]` on s3_uploads → `UploadError` with code `upload` and `retryable` True (6.2)
- **TC-47**: Fake faults `[503, 503, 503, 503]` on s3_uploads, upload PNG → faults still holds one `503`, so 3 calls occurred (6.2)
- **TC-21**: Fake faults `[503, 503, 503]` on s3_uploads after one stored PNG → objects unchanged with 1 entry (6.4)
- **TC-22**: Fake faults `[599]` on gcs_uploads → a key, and the faults list is empty (6.3)
- **TC-23**: For each of 400, 403, 404 and 428, fake faults `[status, 503]` on a fresh s3_uploads → faults still holds `[503]` (7.1)
- **TC-24**: Fake faults `[403]` on gcs_uploads → `UploadError` with code `upload` and `retryable` False (7.2)
- **TC-25**: Fake faults `[400]`, `[404]` and `[428]` on s3_uploads → `UploadError` with code `upload` and `retryable` False (7.2)
- **TC-26**: Fake faults `[499, 503]` on gcs_uploads → `UploadError` `upload failed: status 499`, and faults still holds `[503]` (7.3)
- **TC-27**: Fake faults `[403]` on s3_uploads after one stored PNG → objects unchanged with 1 entry (7.4)
- **TC-28**: Two uploads with fixed_id and the name `receipt.png` on s3_uploads → the second gives `UploadError` `a file exists under key: id-1/receipt.png`, not retryable (2.3)
- **TC-29**: The same two uploads on gcs_uploads, the second with PDF → objects under the key still holds PNG (2.3)

---

## Open the upload service

The app reads its settings one time at the start, and gets `Uploads` for the selected provider.

### Files

```diff
 src/expenses/
!├── config.py        # two new fields, and load_settings reads them
 ├── rates.py         # reads the rate fields of Settings
!├── uploads.py       # open_uploads
 └── storage/
+    ├── __init__.py  # PROVIDERS
!    └── gcs.py       # refuses credentials that are not JSON
 tests/
!└── test_config.py   # ENV gets the upload settings
```

### Call Tree

```diff
 load_settings(env) -> Settings
 ├── required(env, name)
+└── PROVIDERS[name].SETTINGS
+open_uploads(settings) -> Uploads
+└── Provider.build(values) -> Store
```

### Implementation

#### `load_settings(env: Mapping[str, str]) -> Settings`

The rate fields stay as they are. Then it reads the upload settings.

```python
name = required(env, "UPLOAD_PROVIDER")
if name not in PROVIDERS:             # before the settings, so an unknown name gives this error (10.3)
    raise ConfigError(f"unknown upload provider: {name}")
upload_settings = {key: required(env, key) for key in PROVIDERS[name].SETTINGS}
```

#### `open_uploads(settings: Settings) -> Uploads`

In `src/expenses/uploads.py`. The app calls it at start, after `load_settings`. It calls `PROVIDERS[settings.upload_provider].build(settings.upload_settings)`.

#### `PROVIDERS: dict[str, Provider]`

In `src/expenses/storage/__init__.py`: `{"s3": s3, "gcs": gcs}`. A new provider is one module and one entry here. `load_settings` reads the dict at each call, so a test can add an entry with `mock.patch.dict`.

| Failure | Error |
|---------|-------|
| `UPLOAD_PROVIDER` or a setting of the provider is missing or blank | `ConfigError`: `missing setting: {name}`, from `required` |
| `GCS_CREDENTIALS` is not JSON | `ConfigError`: `invalid setting: GCS_CREDENTIALS`, from `gcs.build` |

### Test Cases

New cases in `tests/test_config.py`. They share this data:

- **PNG**: the 8 PNG signature bytes and then `b"0" * 8`.
- **ENV_S3**: the `ENV` of `tests/test_config.py` with `UPLOAD_PROVIDER` `s3` and the four S3 settings, bucket `receipts`.
- **ENV_GCS**: the same with `gcs`, `GCS_CREDENTIALS` `{}`, and bucket `receipts`.
- **memory_provider**: a test-only provider with setting `MEMORY_BUCKET`, and a store with a dict and a `faults` list of statuses.
- **both_fakes**: `cloudsdk.s3.S3Client` and `cloudsdk.gcs.Client`, patched to give two known fakes.

#### Edge Cases

Test the start of the app through `load_settings` and `open_uploads` (small):

- **TC-30**: Open with ENV_S3 and upload PNG → the file is in the `S3Client` of the store, bucket `receipts` (8.1)
- **TC-31**: Open with ENV_GCS and upload PNG → the file is in the `gcs.Client` of the store, bucket `receipts` (8.2)
- **TC-32**: Load ENV_S3 → rate URL, token and base currency are `https://rates.example.invalid`, `token-1` and `EUR` (8.3)
- **TC-33**: Load ENV_S3 without `UPLOAD_PROVIDER` → `ConfigError` `missing setting: UPLOAD_PROVIDER` (9.1)
- **TC-34**: Load ENV_S3 with `UPLOAD_PROVIDER` set to a space → `ConfigError` `missing setting: UPLOAD_PROVIDER` (9.1, 9.2)
- **TC-35**: Load ENV_S3 with `UPLOAD_PROVIDER` `azure` → `ConfigError` `unknown upload provider: azure` (10.1, 10.2)
- **TC-36**: Load ENV_S3 with `UPLOAD_PROVIDER` `azure` and no `S3_BUCKET` → `ConfigError` `unknown upload provider: azure` (10.3)
- **TC-37**: Load ENV_S3 without `S3_SECRET_ACCESS_KEY` → `ConfigError` `missing setting: S3_SECRET_ACCESS_KEY` (11.1, 11.2)
- **TC-38**: Load ENV_GCS with `GCS_BUCKET` blank → `ConfigError` `missing setting: GCS_BUCKET` (11.1)
- **TC-39**: Register memory_provider as `memory`, set `UPLOAD_PROVIDER` `memory`, open, and upload PNG → a key, and its dict holds PNG under it (12.1)
- **TC-40**: Open with ENV_S3 on both_fakes, faults `[503, 503, 503]` on the S3 fake, upload PNG → `UploadError`, and both fakes hold no object (6.4)
- **TC-41**: Open memory_provider as in TC-39, with faults `[503]`, and upload PNG → a key, and its dict has 1 entry (12.2)
- **TC-46**: Load ENV_GCS with `GCS_CREDENTIALS` `{`, and open → `ConfigError` `invalid setting: GCS_CREDENTIALS` (14.1, 14.2)

For 9.2, 10.2, 11.2 and 14.2, the app has no store when `load_settings` or `open_uploads` raises, so no file can change.

### Blast Radius

**Safety fact:** `load_settings` returns the same rate fields as before, and `Settings` construction with only rate fields keeps working.

**Proof:** TC-32, and the present tests of `tests/test_rates.py`.

| Code | What can break |
|------|----------------|
| `tests/test_config.py:6` | `ENV` has no `UPLOAD_PROVIDER`, so the three present cases raise `ConfigError` until `ENV` gets the upload settings |
| `src/expenses/rates.py:14` | A required new field in `Settings` breaks `Settings(url, token)` in `tests/test_rates.py:14` |
| `src/expenses/config.py:22` | An import cycle, if `storage` imports `config` |

---

## Migration and Compatibility

Each deployment must set `UPLOAD_PROVIDER` and the settings of its provider, or the app does not start. The new `Settings` fields have defaults, so present callers keep working.

---

## Correctness Properties

### Property 1: Retryable statuses

For any status from 100 to 699, `upload_error` gives `retryable` True only for 429 and for 500 to 599.

**Validates: Requirements 6.1, 6.3, 7.1, 7.3**

### Property 2: Size limit

For any length from 0 to 10,000,000, a PNG of that length gives no size error. For any larger length, the size error comes first.

**Validates: Requirements 3.1, 3.2, 4.1, 4.3**
