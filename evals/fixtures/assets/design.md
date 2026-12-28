# Design Document: Asset Storage

## Introduction

Staff keep photos and videos of the dishes on their phones, and lose them with the phone. This feature stores them in the dashboard. The owner can view, download and delete an asset, and the other pages stay responsive.

---

## Overview

The API stores the upload in a staging folder and puts a job in a queue. A separate worker processes the file and sends the result to the bucket.

### Key Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Processing | A separate worker process | CPU work does not block the requests |
| Queue | A `jobs` table in Postgres | The stack has Postgres, so no new system is necessary |
| Links | Signed links of the bucket, 15 minutes | The bucket refuses an old link with no work of the API |

---

## Architecture

The API does only I/O work. The Worker does all CPU work.

### Design Approach

**Backend:** Layered

- **Why:** the API has few rules.
- **Rejected:** Vertical slice, because all routes share the owner check.

**Frontend:** Feature folders + query cache

- **Why:** the page shows server data.
- **Rejected:** By type, because more pages come later.

```text
route -> service (rules) -> repository -> Postgres
page -> hook -> api -> route
```

```text
backend/
├── app/
│   └── assets/  # the API and its part of the data
└── worker/      # the processing
frontend/
└── app/
    └── assets/  # the dashboard page
```

| Folder | Holds | Can import |
|---|---|---|
| `backend/app/assets/` | The routes, the owner check and the queries | Nothing of `worker/` |
| `backend/worker/` | The processing | The queries of `backend/app/assets/` |
| `frontend/app/assets/` | The page, its hook and its calls | Nothing of `backend/` |

```mermaid
flowchart LR
    Dashboard -->|upload, list, link, delete| API
    API -->|original file| Staging[Staging Folder]
    API -->|asset.process| Worker
    Worker -->|read and delete| Staging
    Worker -->|processed file| Bucket
    API -->|asset.remove| Worker
```

After an upload, the dashboard calls `GET /assets/{id}/status` every 3 seconds until the asset is `ready` or `failed`.

### Alternatives Considered

#### Shape A: a separate worker (selected)

```text
Dashboard -> API -> asset.process -> Worker -> Bucket
```

#### Shape B: a thread pool in the API

```text
Dashboard -> API -> thread pool -> Bucket
```

**Reason:** in Shape B, a long video takes the CPU of the process that answers the requests.

---

## Components and Interfaces

| Component | Responsibility |
|---|---|
| Dashboard | Shows the assets of the staff member, and uploads files |
| API | Checks the owner, stores the upload, signs the links |
| Worker | Processes the files, and removes the files of deleted assets |
| Staging Folder | Holds each original file until the worker has read it |
| Bucket | Outside system. Holds the processed files |

### Messages

| Message | From | To | Data | On failure |
|---|---|---|---|---|
| `POST /assets` | Dashboard | API | The file, its type | 413 or 415, and nothing is stored |
| `GET /assets` | Dashboard | API | None | The dashboard shows an error |
| `GET /assets/{id}/link` | Dashboard | API | Asset ID | See Error Handling |
| `DELETE /assets/{id}` | Dashboard | API | Asset ID | See Error Handling |
| `asset.process` | API | Worker | Asset ID, staging path, type | 3 attempts, then the asset is `failed` |
| `asset.remove` | API | Worker | Object key | The worker tries again each hour until the object is gone |
| `put object` | Worker | Bucket | Object key, processed file | The attempt of `asset.process` fails |
| `delete object` | Worker | Bucket | Object key | The worker keeps the `asset.remove` job |

---

## Processing

### Processing a File

When the worker takes an `asset.process` job, it does these steps:

1. Read the original file from the staging folder
2. Delete the original file from the staging folder
3. Process the file:
   - Image: a maximum of 2048 pixels on the long side
   - Video: 720p
4. Send the result to the bucket, and set the asset to `ready`

If step 3 or 4 fails, the job goes back to the queue for the next attempt.

---

## Data Models

The API owns the asset row. The Worker changes only its state.

```mermaid
stateDiagram-v2
    [*] --> processing
    processing --> ready
    processing --> failed: 3 attempts
    ready --> [*]: delete
    failed --> [*]: delete
```

A delete removes the row at once. The `asset.remove` job then removes the object from the bucket.

---

## Error Handling

| Condition | Guard | Result |
|---|---|---|
| The file is too large | The API counts the bytes of the upload | 413 `file is too large` |
| The type is not an image or a video | The API reads the first bytes | 415 `file type is not permitted` |
| The asset does not exist | No row with this ID | 404 `asset not found` |
| The asset has another owner | The owner of the row is not the staff member | 403 `not your asset` |
| The bucket does not answer | A timeout of 10 seconds in the worker | The attempt fails |

---

## Testing Strategy

The backend tests use pytest. Ann owns the image `a-1`, and Ben owns no asset.

### Seams

- **S1** (medium): the routes of the API with a test database and a bucket in memory. Catches: wrong owner checks and states. Misses: the real bucket.
- **S2** (medium): the jobs of the Worker with a test database and a bucket in memory. Catches: wrong states. Misses: the speed of a real video.

### Integration Tests

Test the routes (S1):

- **TC-1**: Ann uploads an image of 1 MB → the asset is `processing`, and 1 job is in the queue (pending)
- **TC-2**: Ann uploads an image of 21 MB → 413 `file is too large` (pending)
- **TC-3**: Ann asks for the link of `a-1` → a link that expires after 15 minutes (pending)
- **TC-4**: Ann deletes `a-1` → the list of Ann is empty (pending)

Test the jobs (S2):

- **TC-5**: the worker processes the image of Ann → the asset is `ready`, and the bucket has 1 object (pending)
- **TC-6**: the worker removes the object of `a-1` → the bucket has 0 objects (pending)

### Edge Cases

Test the refusals (S1):

- **TC-7**: Ben asks for the link of `a-1` → 403 `not your asset` (pending)
- **TC-8**: Ann asks for the link of the unknown asset `a-9` → 404 `asset not found` (pending)

### Blast Radius

**Safety fact:** a request never waits for the processing of a file.

**Proof:** TC-1

- None. The repository has no code that the change can break.

---

## Correctness Properties

### Property 1: Only the owner gets a link

For any asset and any staff member who is not its owner, the API gives no link.
