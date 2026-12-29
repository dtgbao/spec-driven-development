# Implementation Plan: upload-service

## Overview

Task 1 stores a receipt in S3 through `Uploads`, and each later task adds one rule of the upload or of the start. The provider setting comes after the upload rules, because `open_uploads` needs complete adapters.

## Tasks

### 1. Store a receipt in S3

_Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2, 5.1, 5.2, 5.3, 5.4, 13.1, 13.2, 13.3_

- [ ] 1.1 Write failing tests in class `StoreTests` (TC-1, TC-2, TC-4, TC-6, TC-7, TC-8, TC-9, TC-10, TC-42, TC-43, TC-44, TC-45)
- [ ] 1.2 Add `Store`, `Provider` and `StoreFault(status)` to `storage/base.py`
- [ ] 1.3 Add `S3Store.put`: `put_object` with `IfNoneMatch="*"` and `ContentType`
- [ ] 1.4 Map `ClientError` to `StoreFault` with its `HTTPStatusCode`
- [ ] 1.5 Map `TimeoutError` to `StoreFault(None)`
- [ ] 1.6 Add `SETTINGS` and `build(values)` to `storage/s3.py`
- [ ] 1.7 Add `Uploads(store, *, new_id, sleep)`, with `uuid4().hex` as the default id
- [ ] 1.8 Add `upload`: type from `content_type`, key `<new id>/<safe_name(name)>`, one `put`

**Acceptance:** each receipt upload to S3 returns a new key, and S3 holds the bytes and type there.

### 2. Keep the rate settings unchanged

_Requirements: 8.3_

- [ ] 2.1 Write the test in class `RateSettingsTests` (TC-32)
- [ ] 2.2 Add `ENV_S3` to `tests/test_config.py`: `ENV`, `UPLOAD_PROVIDER` `s3`, four S3 settings, bucket `receipts`

**Acceptance:** `load_settings(ENV_S3)` and the tests of `tests/test_rates.py` pass before and after the change.

### 3. Store a receipt in GCS

_Requirements: 1.3_

- [ ] 3.1 Write failing tests in class `GcsStoreTests` (TC-3, TC-5)
- [ ] 3.2 Add `GcsStore.put`: `upload_from_string` with `if_generation_match=0` and `content_type`
- [ ] 3.3 Map `GoogleAPICallError` to `StoreFault` with its `code`
- [ ] 3.4 Map `TimeoutError` to `StoreFault(None)`
- [ ] 3.5 Add `SETTINGS` and `build(values)` to `storage/gcs.py`

**Acceptance:** an upload to GCS stores the bytes with `image/png` or `application/pdf`.

### 4. Refuse a file over 10,000,000 bytes

_Requirements: 3.1, 3.2, 4.1, 4.2, 4.3_

- [ ] 4.1 Write failing tests in class `SizeTests` (TC-11, TC-12, TC-13, TC-14, TC-15)
- [ ] 4.2 Add `MAX_BYTES = 10_000_000` to `uploads.py`
- [ ] 4.3 Add the size check before the type check: `len(data) > MAX_BYTES` gives `ValidationError`
- [ ] 4.4* Write property tests (P2)

**Acceptance:** a file of 10,000,000 bytes is stored, and a larger file gets the size error with no provider call.

### 5. Stop at once on a refused write

_Requirements: 2.3, 7.1, 7.2, 7.3, 7.4_

- [ ] 5.1 Write failing tests in class `RefusedWriteTests` (TC-23, TC-24, TC-25, TC-26, TC-27, TC-28, TC-29)
- [ ] 5.2 Add `UploadError` with code `upload` to `errors.py`
- [ ] 5.3 Export `UploadError` from `expenses/__init__.py`
- [ ] 5.4 Add `upload_error`: 412 gives `a file exists under key: {key}`
- [ ] 5.5 Add to `upload_error`: other statuses give `upload failed: status {status}`, not retryable
- [ ] 5.6 Add `_put`: map each `StoreFault` with `upload_error`

**Acceptance:** a refused write gives a non-retryable `UploadError` after one attempt, and stored files stay unchanged.

### 6. Retry a transient fault

_Requirements: 6.1, 6.2, 6.3, 6.4_

- [ ] 6.1 Write failing tests in class `TransientFaultTests` (TC-16, TC-17, TC-18, TC-19, TC-20, TC-21, TC-22, TC-47)
- [ ] 6.2 Add to `upload_error`: `None` gives `upload failed: timeout`, retryable
- [ ] 6.3 Add to `upload_error`: 429 and 500 to 599 are retryable
- [ ] 6.4 Call `_put` through `retry` with the injected `sleep`
- [ ] 6.5* Write property tests (P1)

**Acceptance:** a timeout, 429 or 5xx is tried up to 3 times, and the last error is retryable.

### 7. Choose the provider by a setting

_Requirements: 6.4, 8.1, 8.2, 9.1, 9.2, 11.1, 11.2, 12.1, 12.2, 14.1, 14.2_

- [ ] 7.1 Write failing tests in class `UploadSettingsTests` (TC-30, TC-31, TC-33, TC-34, TC-37, TC-38, TC-39, TC-40, TC-41, TC-46)
- [ ] 7.2 Add the upload settings of S3 to `ENV` in `tests/test_config.py`
- [ ] 7.3 Add `PROVIDERS = {"s3": s3, "gcs": gcs}` to `storage/__init__.py`
- [ ] 7.4 Add `upload_provider` and `upload_settings` with defaults to `Settings`
- [ ] 7.5 Read `UPLOAD_PROVIDER` with `required` in `load_settings`
- [ ] 7.6 Read each name of `PROVIDERS[name].SETTINGS` with `required`
- [ ] 7.7 Add `open_uploads(settings)`: build the store from `PROVIDERS`
- [ ] 7.8 Add to `gcs.build`: `GCS_CREDENTIALS` that is not JSON gives `invalid setting: GCS_CREDENTIALS`

**Acceptance:** the setting chooses S3, GCS or a registered test provider, and a missing setting stops `load_settings`.

### 8. Refuse an unknown provider name

_Requirements: 10.1, 10.2, 10.3_

- [ ] 8.1 Write failing tests in class `UnknownProviderTests` (TC-35, TC-36)
- [ ] 8.2 Add the check before the credentials: a name not in `PROVIDERS` gives `ConfigError`

**Acceptance:** `UPLOAD_PROVIDER` `azure` gives `unknown upload provider: azure`, also with a missing credential.

### 9. Verify the full suite

- [ ] 9.1 Run all tests
- [ ] 9.2 Check that the rate settings are unchanged (TC-32)
- [ ] 9.3 Name the new modules in `README.md`

**Acceptance:** all tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "2"] },
    { "id": 1, "tasks": ["3"] },
    { "id": 2, "tasks": ["4"] },
    { "id": 3, "tasks": ["5"] },
    { "id": 4, "tasks": ["6"] },
    { "id": 5, "tasks": ["7"] },
    { "id": 6, "tasks": ["8"] },
    { "id": 7, "tasks": ["9"] }
  ],
  "details": {
    "1": {
      "design": ["Uploads.upload(name: str, data: bytes) -> str", "Store.put(key: str, data: bytes, content_type: str) -> None", "Provider modules"],
      "files": ["src/expenses/uploads.py", "src/expenses/storage/base.py", "src/expenses/storage/s3.py", "tests/test_uploads.py"],
      "tests": ["tests/test_uploads.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_uploads.StoreTests"
    },
    "2": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_config.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_config.RateSettingsTests tests.test_rates"
    },
    "3": {
      "design": ["Store.put(key: str, data: bytes, content_type: str) -> None", "Provider modules"],
      "files": ["src/expenses/storage/gcs.py", "tests/test_uploads.py"],
      "tests": ["tests/test_uploads.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_uploads.GcsStoreTests"
    },
    "4": {
      "design": ["Uploads.upload(name: str, data: bytes) -> str"],
      "files": ["src/expenses/uploads.py", "tests/test_uploads.py"],
      "tests": ["tests/test_uploads.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_uploads.SizeTests"
    },
    "5": {
      "design": ["upload_error(status: int | None, key: str) -> UploadError", "Data Models", "Error Handling"],
      "files": ["src/expenses/errors.py", "src/expenses/__init__.py", "src/expenses/uploads.py", "tests/test_uploads.py"],
      "tests": ["tests/test_uploads.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_uploads.RefusedWriteTests"
    },
    "6": {
      "design": ["upload_error(status: int | None, key: str) -> UploadError", "Uploads.upload(name: str, data: bytes) -> str"],
      "files": ["src/expenses/uploads.py", "tests/test_uploads.py"],
      "tests": ["tests/test_uploads.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_uploads.TransientFaultTests"
    },
    "7": {
      "design": ["PROVIDERS: dict[str, Provider]", "load_settings(env: Mapping[str, str]) -> Settings", "open_uploads(settings: Settings) -> Uploads", "Data Models"],
      "files": ["src/expenses/config.py", "src/expenses/storage/__init__.py", "src/expenses/storage/gcs.py", "src/expenses/uploads.py", "tests/test_config.py"],
      "tests": ["tests/test_config.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_config.UploadSettingsTests tests.test_config.ConfigTests"
    },
    "8": {
      "design": ["load_settings(env: Mapping[str, str]) -> Settings"],
      "files": ["src/expenses/config.py", "tests/test_config.py"],
      "tests": ["tests/test_config.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_config.UnknownProviderTests"
    },
    "9": {
      "kind": "final",
      "design": ["Blast Radius"],
      "files": ["README.md"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

## Notes

- The `storage` modules never import `config`, or `load_settings` gets an import cycle.
- The tests of `Uploads` use the `faults` list of the fakes and a `sleep` that does nothing.
- The cases of S2 go in `tests/test_config.py`.
