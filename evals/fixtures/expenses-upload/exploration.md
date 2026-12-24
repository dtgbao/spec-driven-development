# Exploration: upload-service

**Test command:** `PYTHONPATH=src python3 -m unittest discover -s tests` (exit 0, 16 tests)
**Standards:** none (no coding-standards skill in .claude/, .agents/ or .github/skills/)

## How it works today
- No upload service exists. `src/expenses/` has config, errors, files, rates, reports, retry. Nothing there imports `cloudsdk`. `src/expenses/*.py`
- Three offline SDK fakes keep objects in memory: S3 `src/cloudsdk/s3.py:19`, GCS `src/cloudsdk/gcs.py:70`, Azure `src/cloudsdk/azure.py:34`.
- Each fake has a different upload call and a different constructor:
  - S3 `put_object(Bucket, Key, Body, ContentType, IfNoneMatch)`, built with `aws_access_key_id`, `aws_secret_access_key`, `region_name`. `s3.py:19,29`
  - GCS `client.bucket(b).blob(k).upload_from_string(data, content_type, if_generation_match)`, built with `project`, `credentials: dict`. `gcs.py:44,70`
  - Azure `service.get_blob_client(container, blob).upload_blob(data, overwrite, content_type)`, built with `account_url`, `credential`. `azure.py:15,34`
- The default on an existing name differs. S3 and GCS replace it. Azure refuses it with a 409 (`ResourceExistsError`). S3 needs `IfNoneMatch="*"` (412), GCS needs `if_generation_match=0` (412) to refuse. `s3.py:30`, `gcs.py:45`, `azure.py:15`
- The default content type differs: S3 `binary/octet-stream`, GCS `text/plain`, Azure `application/octet-stream`.
- The error types differ. S3 raises `ClientError` with the status in `.response["ResponseMetadata"]["HTTPStatusCode"]`. GCS raises `GoogleAPICallError` subclasses with `.code`. Azure raises `HttpResponseError` with `.status_code`. All three raise builtin `TimeoutError` for "timeout". `s3.py:6`, `gcs.py:4`, `azure.py:4`
- Test fault injection: `client.faults = [503, "timeout"]`. Each call pops one. `s3.py:23`, `gcs.py:62`, `azure.py:28`
- `retry(call, attempts=3, delay=0.2, sleep=...)` repeats only `AppError` with `retryable=True`. Any other exception goes through at once. `src/expenses/retry.py:10`
- `Rates` is the pattern for a network client. It takes `Settings` and an injected transport. It maps timeout, 429 and 5xx to `RateError(retryable=True)`, and other statuses to a non-retryable error. `src/expenses/rates.py:17-27`
- `AppError` has `code` and `retryable`. The caller shows code and message to the user. Subclasses: Config, Validation, Report, Rate. `src/expenses/errors.py`
- `config.py` is the only module that reads the environment. `load_settings(env)` reads everything at start and raises `ConfigError`. `Settings` has only `rates_url`, `rates_token`, `base_currency`. `src/expenses/config.py:8-27`
- `files.content_type(data)` finds PNG, JPEG or PDF from the first bytes. `safe_name(name)` cleans the name. Both raise `ValidationError`. `src/expenses/files.py`
- The tests use `unittest`, and pytest is not installed. `tests/test_cloudsdk.py` covers only the fakes. No test uses the app with them. README gives the test command. `README.md`

## Why it is so
- Standard library only, because finance installs on a server with no package index. 50be494. So the real SDKs (boto3, google-cloud-storage, azure-storage-blob) cannot be dependencies.
- `cloudsdk` is offline and in memory, because the tests and the development server have no network. 3627598
- Retry only on `retryable=True`, because an old script retried a refused request 40 times and the rate service blocked us. 592e3ad
- All settings are read in `config.py` at start, because two modules read one value under different names and a deploy used the wrong rate service. dc068c7
- Content type comes from the bytes, not the name, because staff sent a program named receipt.pdf. c0b9d9d
- The reason for the different defaults per SDK: they copy the real SDKs. 3627598 says only "no network". Why this repo has three providers: unknown.

## What the change can touch
- New module for the upload service, likely `src/expenses/` (the only app package). Location: unknown.
- `src/expenses/config.py:8-27`: provider choice and credentials for three SDKs have no setting now.
- `src/expenses/errors.py`: no upload error type exists. The three SDK error shapes need a mapping to `AppError` with `retryable`.
- `src/expenses/retry.py`: reuse for transient faults (429, 5xx, timeout).
- `src/expenses/files.py`: `content_type` and `safe_name` can serve the upload input.
- `tests/`: a new test file, with the `faults` hook of the fakes for retry cases.
- `README.md`: layout and test command.

## Not answered by the code
- Which providers at first: all three fakes, or one chosen per deploy? Or one upload to several at once?
- "Multiple cloud providers": the choice per call, per deploy by config, or a copy to all?
- What is uploaded (receipts for expense reports?), and who calls the service? Nothing calls it now.
- If a name exists, should the service refuse or replace? The SDKs differ.
- Which result must the caller get (a key, URL, etag)? The SDKs return different things.
- Is a real SDK to be used in production? That breaks the standard-library-only rule. Or only the fakes?
- Which statuses are retryable? Should 403 and 400 stop at once?
- Size limits, streaming, or large files: none in the code.
- Downloads or deletes: in scope, or upload only?
