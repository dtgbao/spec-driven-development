# Requirements Document

## Introduction

Staff receipts arrive by email and stay in an inbox. Finance wants each receipt in the cloud storage of the customer's contract, and a new customer next month uses a different cloud. The upload service stores a receipt file with Amazon S3 or Google Cloud Storage, which one deployment setting selects, and gives the caller the same calls and errors for both.

### Success Criteria

- **Flow:** The app stores a receipt with the selected provider and gets its key
- **Typical input:** A PDF or JPEG receipt, less than 5 MB

### Constraints

- Standard library only, and no network. Tests use the offline fakes in `src/cloudsdk/`.
- Only `load_settings` reads the environment (`src/expenses/config.py:1`).
- The caller code is the same for S3 and GCS. A later provider, such as Azure, needs no change in the caller.
- An upload never replaces a stored file. There is no fallback to another provider.
- A retry uses the present `retry()` with its 3 tries (`src/expenses/retry.py:8`).

### Settings

| Name | Provider | Meaning |
|------|----------|---------|
| `UPLOAD_PROVIDER` | all | `s3` or `gcs` |
| `UPLOAD_BUCKET` | all | The bucket that keeps the receipts |
| `AWS_ACCESS_KEY_ID` | `s3` | The access key ID |
| `AWS_SECRET_ACCESS_KEY` | `s3` | The secret key. Secret. |
| `AWS_REGION` | `s3` | The region of the bucket |
| `GCS_PROJECT` | `gcs` | The project of the bucket |
| `GCS_CREDENTIALS` | `gcs` | The service account key as JSON text. Secret. |

## Out of Scope

- Azure. It comes later.
- The real cloud SDKs and the real network.
- An upload to several providers, or a fallback between providers.
- A choice of provider by the caller.
- A download or read API.
- Reading the receipts from the email inbox.
- Attaching the key to an expense. `Report.attach_receipt` stays as it is.

## Glossary

| Term | Definition |
|------|-----------|
| **Upload service** | The part of the app that stores a receipt file with the provider of the deployment. |
| **Provider** | The cloud storage of the deployment: S3 or GCS. |
| **Fake** | The offline in-memory client of a provider in `src/cloudsdk/`. |
| **Receipt file** | The bytes and the file name that the caller gives. |
| **Key** | The name of the stored file in the bucket. |
| **Upload result** | The key, the content type and the size in bytes of a stored file. |
| **Temporary failure** | A timeout, status 429 or a status from 500 to 599. |
| **Permanent failure** | Each other failure status of the provider, such as 400, 403, 404 or 412. |
| **UploadError** | A new error with base class `AppError`, code `upload` and the flag `retryable`. |
| **Try** | One call to the provider. |

## Requirements

### Requirement 1: Store a Receipt File

**User Story:** As finance, I want each receipt in the cloud storage of the contract, so that the receipts do not stay in an inbox.

#### Acceptance Criteria

1. WHEN the caller uploads a PNG, JPEG or PDF file of 1 to 10,000,000 bytes, THE Upload service SHALL store it in `UPLOAD_BUCKET` and return the Upload result
2. WHEN the file has exactly 10,000,000 bytes, THE Upload service SHALL store it
3. WHEN the file has only the 3 bytes of the JPEG signature, THE Upload service SHALL store it with content type `image/jpeg` and size 3
4. WHEN the Upload service stores a file, THE stored file SHALL have the uploaded bytes and the returned content type

---

### Requirement 2: Use the Provider of the Deployment

**User Story:** As finance, I want the provider from a deployment setting, so that each customer's files go to the cloud of its contract.

#### Acceptance Criteria

1. WHILE `UPLOAD_PROVIDER` is `s3`, THE Upload service SHALL store each file with the S3 Fake only
2. WHILE `UPLOAD_PROVIDER` is `gcs`, THE Upload service SHALL store each file with the GCS Fake only
3. THE Upload service SHALL take the same arguments and return the same Upload result for S3 and for GCS

---

### Requirement 3: Give Each Upload a New Key

**User Story:** As finance, I want a new key for each upload, so that two receipts with one name both stay.

#### Acceptance Criteria

1. WHEN the caller uploads two files with the same file name, THE Upload service SHALL return two different keys
2. WHEN the caller uploads two files with the same file name, THE bucket SHALL keep both files with their own bytes
3. THE key SHALL have the form `receipts/<32 lowercase hex digits>/<clean name>`, where the clean name is the result of `safe_name`

---

### Requirement 4: Keep a Stored File Unchanged

**User Story:** As finance, I want no upload to replace a stored file, so that no receipt is lost.

#### Acceptance Criteria

1. IF the key of an upload exists in the bucket, THEN THE Upload service SHALL raise UploadError with `retryable=False`
2. IF the key of an upload exists in the bucket, THEN THE Upload service SHALL keep the stored file unchanged

---

### Requirement 5: Refuse an Empty File

**User Story:** As finance, I want an empty file refused, so that each stored receipt has content.

#### Acceptance Criteria

1. IF the file has 0 bytes, THEN THE Upload service SHALL raise `ValidationError` with the message `the file is empty`
2. IF the file has 0 bytes, THEN THE Upload service SHALL store nothing and call the provider zero times

---

### Requirement 6: Refuse a File Over 10,000,000 Bytes

**User Story:** As finance, I want a large file refused, so that the storage keeps only receipts of a usual size.

#### Acceptance Criteria

1. IF the file has 10,000,001 bytes or more, THEN THE Upload service SHALL raise `ValidationError` with the message `the file is larger than 10000000 bytes`
2. IF the file is too large, THEN THE Upload service SHALL store nothing and call the provider zero times
3. IF the file is too large and is not PNG, JPEG or PDF, THEN THE Upload service SHALL give the error `the file is larger than 10000000 bytes`

---

### Requirement 7: Refuse a File That Is Not a Receipt

**User Story:** As finance, I want the file type from the content, so that a program named `receipt.pdf` is not stored.

#### Acceptance Criteria

1. IF the content of the file is not PNG, JPEG or PDF, THEN THE Upload service SHALL raise `ValidationError` with the message `the file is not a PNG, JPEG or PDF`
2. IF the file name is `receipt.pdf` and the content is not PDF, THEN THE Upload service SHALL give the same error
3. IF the content is not PNG, JPEG or PDF, THEN THE Upload service SHALL store nothing and call the provider zero times
4. IF the file is empty, THEN THE Upload service SHALL give the error `the file is empty`, not the type error

---

### Requirement 8: Refuse a File With No Usable Name

**User Story:** As finance, I want a usable name in each key, so that a person can recognize a stored receipt.

#### Acceptance Criteria

1. IF the file name has no letter, digit, dot, hyphen or underscore that `safe_name` keeps, such as `...`, THEN THE Upload service SHALL raise `ValidationError` with the message `the file has no usable name`
2. IF the file name is not usable, THEN THE Upload service SHALL store nothing and call the provider zero times
3. IF the content is not PNG, JPEG or PDF and the name is not usable, THEN THE Upload service SHALL give the error `the file is not a PNG, JPEG or PDF`

---

### Requirement 9: Retry a Temporary Failure

**User Story:** As finance, I want a temporary failure tried again, so that a short outage does not lose a receipt.

#### Acceptance Criteria

1. WHEN the first 2 Tries give a Temporary failure and the third Try passes, THE Upload service SHALL store the file and return the Upload result
2. WHEN a Try gives a timeout, status 429, status 500 or status 503, THE Upload service SHALL make the next Try
3. WHEN the GCS Fake gives status 502, which has no error class, THE Upload service SHALL make the next Try

---

### Requirement 10: Report a Temporary Failure After the Last Try

**User Story:** As a caller, I want to know that a failure was temporary, so that finance can try the upload later.

#### Acceptance Criteria

1. IF all 3 Tries give a Temporary failure, THEN THE Upload service SHALL raise UploadError with `retryable=True`
2. IF all 3 Tries give a Temporary failure, THEN THE UploadError message SHALL be `upload failed (temporary): <cause>`, where the cause is `timeout` or `status <code>` of the last Try
3. IF all 3 Tries give a Temporary failure, THEN THE Upload service SHALL make no fourth Try and store nothing

---

### Requirement 11: Report a Permanent Failure Without Retry

**User Story:** As a caller, I want a permanent failure at once, so that a refused request is not repeated.

#### Acceptance Criteria

1. IF a Try gives a Permanent failure, such as status 403, THEN THE Upload service SHALL raise UploadError with `retryable=False`
2. IF a Try gives a Permanent failure, THEN THE UploadError message SHALL be `upload failed (permanent): status <code>`
3. IF a Try gives a Permanent failure, THEN THE Upload service SHALL make no other Try and store nothing
4. WHEN the first Try gives status 503 and the second Try gives status 403, THE Upload service SHALL raise the permanent UploadError after 2 Tries

---

### Requirement 12: Give the Same Error for Both Providers

**User Story:** As a caller, I want one kind of error, so that my code does not depend on the provider.

#### Acceptance Criteria

1. WHEN the S3 Fake and the GCS Fake give the same status or a timeout, THE Upload service SHALL raise UploadError with the same code, message and `retryable` flag
2. THE Upload service SHALL raise no `ClientError`, `GoogleAPICallError` or `TimeoutError` to the caller

---

### Requirement 13: Read the Upload Settings at the Start

**User Story:** As an operator, I want the upload settings read at the start, so that a wrong setting stops the start and not an upload.

#### Acceptance Criteria

1. WHEN the environment has `UPLOAD_PROVIDER` and each setting that this provider needs, THE `load_settings` SHALL return the Settings with these values
2. WHILE `UPLOAD_PROVIDER` is `s3`, THE `load_settings` SHALL need no `GCS_` setting
3. WHILE `UPLOAD_PROVIDER` is `gcs`, THE `load_settings` SHALL need no `AWS_` setting
4. THE `repr` of the Settings SHALL not show the values of `AWS_SECRET_ACCESS_KEY` and `GCS_CREDENTIALS`

---

### Requirement 14: Refuse a Missing Provider

**User Story:** As an operator, I want a missing provider refused, so that no deployment starts without a provider.

#### Acceptance Criteria

1. IF `UPLOAD_PROVIDER` is missing or blank, THEN THE `load_settings` SHALL raise `ConfigError` with the message `missing setting: UPLOAD_PROVIDER`
2. IF `UPLOAD_PROVIDER` is missing or blank, THEN THE `load_settings` SHALL return no Settings and keep the app unstarted

---

### Requirement 15: Refuse an Unknown Provider

**User Story:** As an operator, I want an unknown provider refused, so that a wrong value stops the start.

#### Acceptance Criteria

1. IF `UPLOAD_PROVIDER` is not `s3` or `gcs`, such as `azure`, THEN THE `load_settings` SHALL raise `ConfigError` with the message `unknown upload provider: azure`
2. IF `UPLOAD_PROVIDER` is unknown, THEN THE `load_settings` SHALL return no Settings and keep the app unstarted
3. IF `UPLOAD_PROVIDER` is unknown and the provider settings are missing, THEN THE `load_settings` SHALL give the error `unknown upload provider: <value>`

---

### Requirement 16: Refuse a Missing Provider Setting

**User Story:** As an operator, I want a missing provider setting refused, so that the first upload does not fail.

#### Acceptance Criteria

1. IF a setting that the selected provider needs is missing or blank, THEN THE `load_settings` SHALL raise `ConfigError` with the message `missing setting: <name>`
2. IF a setting that the selected provider needs is missing, THEN THE `load_settings` SHALL return no Settings and keep the app unstarted

---

### Requirement 17: Refuse Invalid GCS Credentials

**User Story:** As an operator, I want invalid GCS credentials refused, so that a wrong value stops the start.

#### Acceptance Criteria

1. IF `GCS_CREDENTIALS` is not the JSON text of an object, THEN THE `load_settings` SHALL raise `ConfigError` with the message `invalid setting: GCS_CREDENTIALS`
2. IF `GCS_CREDENTIALS` is not valid, THEN THE `load_settings` SHALL return no Settings and keep the app unstarted
