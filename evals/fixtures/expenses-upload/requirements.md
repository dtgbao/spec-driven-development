# Requirements Document

## Introduction

Staff send receipts by email, and the files stay in an inbox. Finance wants them in cloud storage. The expenses app gets an upload service that stores a receipt with the one provider that the deployment chooses, and returns the key of the stored file. This change supports S3 and GCS.

### Success Criteria

- **Flow:** The app stores a receipt with the chosen provider and gets its key
- **Typical input:** A PDF or JPEG receipt, less than 5 MB

### Constraints

- Standard library only. The service uses the offline fakes in `src/cloudsdk/`, not the real SDKs.
- `config.py` reads the provider setting at start.
- Retries use the existing `retry` helper: 3 attempts in total.
- A later provider does not change the callers or the upload rules.

## Out of Scope

- The Azure provider and the real SDKs.
- A choice of provider per call, or a copy in several providers.
- Download, delete, and replacing a stored file.

## Glossary

| Term | Definition |
|------|-----------|
| **Upload Service** | The new service that the expenses app calls to store a receipt. |
| **Provider** | One cloud storage, such as S3 or GCS. |
| **Known providers** | The providers that the provider setting can name. |
| **Key** | The name under which the provider stores the file. The service returns it. |
| **Transient fault** | A timeout, status 429, or a status from 500 to 599. |
| **Settings** | The values that `load_settings` reads from the environment at start. |

## Requirements

### Requirement 1: Store a Receipt and Return Its Key

**User Story:** As finance, I want each receipt in cloud storage, so that no receipt stays in an inbox.

#### Acceptance Criteria

1. WHEN the expenses app uploads a PNG, JPEG or PDF file, THE Upload Service SHALL return a key.
2. WHEN the Upload Service returns a key, THE provider of the deployment SHALL hold the same bytes under that key.
3. WHEN the Upload Service stores a file, THE provider SHALL hold the content type found from the first bytes: `image/png`, `image/jpeg` or `application/pdf`.
4. WHEN the expenses app uploads, THE Upload Service SHALL take no provider name from the caller.

---

### Requirement 2: Keep Both Files With One Name

**User Story:** As finance, I want each upload kept, so that no receipt replaces another receipt.

#### Acceptance Criteria

1. WHEN two uploads have the same file name, THE Upload Service SHALL return two different keys.
2. WHEN two uploads have the same file name, THE provider SHALL hold both files under their keys.
3. IF a file exists under the key of an upload, THEN THE Upload Service SHALL raise an `AppError` with `retryable` False and keep the stored file unchanged.

---

### Requirement 3: Accept a File up to 10,000,000 Bytes

**User Story:** As finance, I want receipts up to 10 MB stored, so that large scans go into storage.

#### Acceptance Criteria

1. WHEN a file has 9,999,999 bytes, THE Upload Service SHALL store it and return its key.
2. WHEN a file has exactly 10,000,000 bytes, THE Upload Service SHALL store it and return its key.

---

### Requirement 4: Refuse a File Larger Than 10,000,000 Bytes

**User Story:** As finance, I want too large files refused early, so that no upload starts for them.

#### Acceptance Criteria

1. IF a file has 10,000,001 bytes or more, THEN THE Upload Service SHALL raise a `ValidationError` with `retryable` False and the message `the file is larger than 10000000 bytes`.
2. IF the Upload Service refuses a file for its size, THEN THE Upload Service SHALL make no call to the provider and keep all stored files unchanged.
3. IF a file is too large and is not a PNG, JPEG or PDF, THEN THE Upload Service SHALL give the size error of 4.1.

---

### Requirement 5: Refuse a File of Another Type

**User Story:** As finance, I want only receipt file types stored, so that no program goes into storage.

#### Acceptance Criteria

1. IF the first bytes are not a PNG, JPEG or PDF signature, THEN THE Upload Service SHALL raise a non-retryable `ValidationError` with the message `the file is not a PNG, JPEG or PDF`.
2. IF a file is named `receipt.pdf` but its bytes are not a PDF, THEN THE Upload Service SHALL give the error of 5.1.
3. IF the Upload Service refuses a file for its type, THEN THE Upload Service SHALL make no call to the provider and keep all stored files unchanged.
4. IF a file is empty, THEN THE Upload Service SHALL give the error of 5.1.

---

### Requirement 6: Retry a Transient Fault

**User Story:** As a staff member, I want a short fault of the storage repeated, so that my receipt is stored without a new try.

#### Acceptance Criteria

1. WHEN the provider gives a timeout, status 429, 500 or 503 and the next attempt passes, THE Upload Service SHALL return the key and store one file.
2. IF the provider gives a transient fault on all 3 attempts, THEN THE Upload Service SHALL raise an `AppError` with code `upload` and `retryable` True.
3. IF the provider gives status 599, THEN THE Upload Service SHALL try the upload again.
4. IF the provider gives a transient fault on all 3 attempts, THEN THE Upload Service SHALL keep the stored files of each provider unchanged.

---

### Requirement 7: Stop at Once on Other Faults

**User Story:** As finance, I want a refused request not repeated, so that the provider does not block the app.

#### Acceptance Criteria

1. IF the provider gives status 400, 403, 404 or 428, THEN THE Upload Service SHALL make no other attempt.
2. IF the provider gives status 400, 403, 404 or 428, THEN THE Upload Service SHALL raise an `AppError` with code `upload` and `retryable` False.
3. IF the provider gives status 499, THEN THE Upload Service SHALL make no other attempt.
4. IF the provider gives status 400, 403, 404 or 428, THEN THE Upload Service SHALL keep all stored files unchanged.

---

### Requirement 8: Choose the Provider by a Setting

**User Story:** As an operator, I want one setting to choose the provider, so that each deployment uses one storage.

#### Acceptance Criteria

1. WHEN the provider setting is `s3`, THE Upload Service SHALL store files in S3.
2. WHEN the provider setting is `gcs`, THE Upload Service SHALL store files in GCS.
3. WHEN `load_settings` reads valid upload settings, THE `load_settings` function SHALL return the rate settings unchanged.

---

### Requirement 9: Refuse a Missing Provider Setting

**User Story:** As an operator, I want a missing setting to stop the start, so that no upload fails later.

#### Acceptance Criteria

1. IF the provider setting is missing or blank, THEN `load_settings` SHALL raise `ConfigError` with the message `missing setting: <name of the setting>`.
2. IF the provider setting is missing or blank, THEN THE app SHALL not start, and all stored files stay unchanged.

---

### Requirement 10: Refuse an Unknown Provider Name

**User Story:** As an operator, I want an unknown provider name to stop the start, so that no upload goes to a wrong storage.

#### Acceptance Criteria

1. IF the provider setting names no known provider, such as `azure`, THEN `load_settings` SHALL raise a `ConfigError` that names the value.
2. IF the provider setting names no known provider, THEN THE app SHALL not start, and all stored files stay unchanged.
3. IF the provider name is unknown and a credential is missing, THEN `load_settings` SHALL give the error of 10.1.

---

### Requirement 11: Refuse a Missing Provider Credential

**User Story:** As an operator, I want a missing credential to stop the start, so that no upload fails later.

#### Acceptance Criteria

1. IF a setting that the chosen provider needs is missing or blank, THEN `load_settings` SHALL raise `ConfigError` with the message `missing setting: <name of the setting>`.
2. IF a setting that the chosen provider needs is missing, THEN THE app SHALL not start, and all stored files stay unchanged.

---

### Requirement 12: Use Another Known Provider

**User Story:** As finance, I want the service to work the same with a later provider, so that a new customer contract does not change the app.

#### Acceptance Criteria

1. WHEN the provider setting names a known provider that is not built in, THE Upload Service SHALL store the file with it and return its key.
2. WHEN a provider that is not built in gives status 503 and the next attempt passes, THE Upload Service SHALL return the key and store one file.

---

### Requirement 13: Refuse a File With No Usable Name

**User Story:** As finance, I want a readable name in each key, so that I can find a receipt.

#### Acceptance Criteria

1. IF the last part of the file name has no ASCII letter, digit or underscore, THEN THE Upload Service SHALL raise a non-retryable `ValidationError` with the message `the file has no usable name`.
2. IF the Upload Service refuses a file for its name, THEN THE Upload Service SHALL make no call to the provider and keep all stored files unchanged.
3. IF a file has a refused type and no usable name, THEN THE Upload Service SHALL give the error of 5.1.

---

### Requirement 14: Refuse Wrong GCS Credentials

**User Story:** As finance, I want the app to stop at start when the GCS credentials are damaged, so that no upload fails later.

#### Acceptance Criteria

1. IF the provider setting is `gcs` and `GCS_CREDENTIALS` is not JSON, THEN THE start of the app SHALL raise `ConfigError` with the message `invalid setting: GCS_CREDENTIALS`.
2. IF `GCS_CREDENTIALS` is not JSON, THEN THE app SHALL not start, and all stored files stay unchanged.
