# Implementation Plan: upload-service

## Overview

The upload path comes first: store a file, refuse a bad file, then map the failures of the provider. The settings come in a parallel chain, and the wiring from the settings to the provider joins both chains at the end.

## Tasks

### 1. Store a receipt under a new key

_Requirements: 1.1, 1.2, 1.3, 1.4, 2.3, 3.1, 3.2, 3.3_

- [x] 1.1 Write failing tests in `StoreTests` for each provider (TC-1, TC-2, TC-3, TC-4, TC-5, TC-6, TC-24, TC-25, TC-26)
- [x] 1.2 Add `UploadResult` and the `Store` protocol to `upload.py`
- [x] 1.3 Add `S3Store.put_new`: `put_object` with `ContentType`, no precondition yet
- [x] 1.4 Add `GcsStore.put_new`: `upload_from_string` with `content_type`, no precondition yet
- [x] 1.5 Add `Uploader.upload`: content type from `content_type`, key from `new_id` and `safe_name`
- [x] 1.6 Return `UploadResult(key, kind, len(data))`
- [ ] 1.7* Write property tests (P1, P2)

**Acceptance:** an upload on S3 or GCS stores the bytes and returns the same key form, content type and size.

### 2. Refuse a file that is not a receipt

_Requirements: 5.1, 5.2, 6.1, 6.2, 6.3, 7.1, 7.2, 7.3, 7.4, 8.1, 8.2, 8.3_

- [x] 2.1 Write failing tests in `RefusalTests` for each provider (TC-7, TC-8, TC-9, TC-10, TC-11, TC-12, TC-13, TC-14, TC-15, TC-16, TC-17)
- [x] 2.2 Add the check: the file is not empty
- [x] 2.3 Add the check: the file has at most `MAX_BYTES` bytes
- [x] 2.4 Keep the order empty, size, type, name, all before the first try

**Acceptance:** a refused file gives its `ValidationError` and the provider gets no call.

### 3. Retry a temporary failure

_Requirements: 9.1, 9.2, 9.3, 10.1, 10.2, 10.3_

- [x] 3.1 Write failing tests in `TemporaryFailureTests` for each provider (TC-30, TC-31, TC-32, TC-33, TC-34, TC-35, TC-36, TC-37)
- [x] 3.2 Add `UploadError` with code `upload` to `errors.py`
- [x] 3.3 Export `UploadError` from `expenses`
- [x] 3.4 Add `failure`: timeout, 429 and 5xx give a retryable `UploadError`
- [x] 3.5 Catch `TimeoutError` and the SDK error in each adapter; raise `failure(status)` for a temporary status
- [x] 3.6 Re-raise each other SDK error unchanged; task 4 maps it
- [x] 3.7 Call the store through `retry` with the injected `sleep`

**Acceptance:** a temporary failure gets up to 3 tries, then a retryable `UploadError`.

### 4. Report a permanent failure at once

_Requirements: 11.1, 11.2, 11.3, 11.4, 12.1, 12.2_

- [x] 4.1 Write failing tests in `PermanentFailureTests` for each provider (TC-38, TC-39, TC-40, TC-41, TC-42, TC-43)
- [x] 4.2 Add to `failure`: each other status gives a permanent `UploadError`
- [x] 4.3 Raise `failure(status)` in each adapter for each SDK error
- [ ] 4.4* Write property tests (P3)

**Acceptance:** a permanent failure gives one try and a non-retryable `UploadError` on both providers.

### 5. Keep a stored file unchanged

_Requirements: 4.1, 4.2_

- [x] 5.1 Write failing tests in `OverwriteTests` for each provider (TC-28, TC-29, TC-53)
- [x] 5.2 Add `IfNoneMatch="*"` to the `put_object` call of `S3Store`
- [x] 5.3 Add `if_generation_match=0` to the `upload_from_string` call of `GcsStore`

**Acceptance:** an upload to a present key gives a permanent `UploadError` with status 412 and keeps the stored bytes.

### 6. Read the upload settings at the start

_Requirements: 13.1, 13.2, 13.3, 13.4, 14.1, 14.2, 16.1, 16.2_

- [x] 6.1 Write failing tests in `UploadSettingsTests` (TC-18, TC-19, TC-20, TC-21, TC-44, TC-45, TC-48, TC-49, TC-50)
- [x] 6.2 Add the S3 upload settings to `ENV` in `tests/test_config.py`
- [x] 6.3 Add `UploadSettings` and the field `Settings.upload` with default `None`
- [x] 6.4 Add `PROVIDER_SETTINGS` for `s3` and `gcs`
- [x] 6.5 Read `UPLOAD_PROVIDER`, `UPLOAD_BUCKET` and the provider settings with `required`
- [x] 6.6 Parse `GCS_CREDENTIALS` with `json.loads` to a dict

**Acceptance:** `load_settings` returns the upload settings of S3 or GCS and refuses a missing setting.

### 7. Refuse an unknown upload provider

_Requirements: 15.1, 15.2, 15.3_

- [x] 7.1 Write failing tests in `UnknownProviderTests` (TC-46, TC-47)
- [x] 7.2 Add the check: the provider is in `PROVIDER_SETTINGS`, before the other upload settings

**Acceptance:** `UPLOAD_PROVIDER` `azure` gives `ConfigError` `unknown upload provider: azure`.

### 8. Refuse invalid GCS credentials

_Requirements: 17.1, 17.2_

- [x] 8.1 Write failing tests in `GcsCredentialsTests` (TC-51, TC-52)
- [x] 8.2 Add the check: `json.loads` passes and gives a dict

**Acceptance:** `GCS_CREDENTIALS` that is not a JSON object gives `ConfigError` `invalid setting: GCS_CREDENTIALS`.

### 9. Send each file to the deployment provider

_Requirements: 2.1, 2.2_

- [x] 9.1 Write failing tests in `WiringTests` (TC-22, TC-23)
- [x] 9.2 Add `STORES` with one builder for `s3` and one for `gcs`
- [x] 9.3 Add `make_store(settings)`

**Acceptance:** the settings of S3 or GCS give an uploader that stores in that fake only.

### 10. Keep the rate settings working

_Requirements: 13.1_

- [x] 10.1 Write a test that passes before the change (TC-27)

**Acceptance:** a `Settings` with only the rate URL and token gives the USD rate after one 503.

### 11. Verify the full suite

_Requirements: 13.1_

- [x] 11.1 Run all tests
- [x] 11.2 Check that `Rates` works with a `Settings` built by hand (TC-27)

**Acceptance:** all tests pass.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "6", "10"] },
    { "id": 1, "tasks": ["2", "7"] },
    { "id": 2, "tasks": ["3", "8"] },
    { "id": 3, "tasks": ["4"] },
    { "id": 4, "tasks": ["5"] },
    { "id": 5, "tasks": ["9"] },
    { "id": 6, "tasks": ["11"] }
  ],
  "details": {
    "1": {
      "design": ["UploadResult", "Uploader.upload(name: str, data: bytes) -> UploadResult", "Store.put_new(key: str, data: bytes, content_type: str) -> None"],
      "files": ["src/expenses/upload.py", "tests/test_upload.py"],
      "tests": ["tests/test_upload.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_upload.StoreTests"
    },
    "2": {
      "design": ["Uploader.upload(name: str, data: bytes) -> UploadResult", "Error Handling"],
      "files": ["src/expenses/upload.py", "tests/test_upload.py"],
      "tests": ["tests/test_upload.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_upload.RefusalTests"
    },
    "3": {
      "design": ["UploadError(AppError)", "failure(status: int | None) -> UploadError", "Store.put_new(key: str, data: bytes, content_type: str) -> None"],
      "files": ["src/expenses/upload.py", "src/expenses/errors.py", "src/expenses/__init__.py", "tests/test_upload.py"],
      "tests": ["tests/test_upload.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_upload.TemporaryFailureTests"
    },
    "4": {
      "design": ["failure(status: int | None) -> UploadError", "Store.put_new(key: str, data: bytes, content_type: str) -> None"],
      "files": ["src/expenses/upload.py", "tests/test_upload.py"],
      "tests": ["tests/test_upload.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_upload.PermanentFailureTests"
    },
    "5": {
      "design": ["Store.put_new(key: str, data: bytes, content_type: str) -> None"],
      "files": ["src/expenses/upload.py", "tests/test_upload.py"],
      "tests": ["tests/test_upload.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_upload.OverwriteTests"
    },
    "6": {
      "design": ["Reading the Upload Settings", "Data Models", "Blast Radius"],
      "files": ["src/expenses/config.py", "tests/test_config.py"],
      "tests": ["tests/test_config.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_config"
    },
    "7": {
      "design": ["Reading the Upload Settings"],
      "files": ["src/expenses/config.py", "tests/test_config.py"],
      "tests": ["tests/test_config.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_config.UnknownProviderTests"
    },
    "8": {
      "design": ["Reading the Upload Settings"],
      "files": ["src/expenses/config.py", "tests/test_config.py"],
      "tests": ["tests/test_config.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_config.GcsCredentialsTests"
    },
    "9": {
      "design": ["make_store(settings: UploadSettings) -> Store"],
      "files": ["src/expenses/upload.py", "tests/test_upload.py"],
      "tests": ["tests/test_upload.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_upload.WiringTests"
    },
    "10": {
      "kind": "guard",
      "design": ["Blast Radius"],
      "files": ["tests/test_settings_guard.py"],
      "verify": "PYTHONPATH=src python3 -m unittest tests.test_settings_guard"
    },
    "11": {
      "kind": "final",
      "design": ["Blast Radius"],
      "verify": "PYTHONPATH=src python3 -m unittest discover -s tests"
    }
  }
}
```

## Notes

- Standard library only, and no network. Tests use the fakes in `src/cloudsdk/`.
- Each upload test class runs each case on S3 and GCS with `subTest`, unless the case names one provider.
- Each `Uploader` in a test gets a no-op `sleep`.
- `tests/test_upload.py` defines its own S3 and GCS environments; it does not import `test_config`.
