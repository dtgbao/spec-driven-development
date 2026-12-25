# Asset storage

Members upload images and videos on a dashboard. Each member sees only their own assets.

## Start

You need Docker, uv, Node.js 22 or later, and ffmpeg.

```bash
./start.sh
```

Open http://127.0.0.1:55300 and select `ana` or `ben`. Ctrl+C stops the app. `dev.env` has all settings and ports.

## Test

```bash
uv run pytest
```

```bash
npm --prefix dashboard test
```

## How it works

```text
browser ──1 POST /api/assets──────────▶ web ──▶ SQLite (var/assets.db)
   │                                                 ▲
   ├──2 PUT the file──▶ bucket: incoming/<id>        │ claim, save
   │                        │                        │
   └──3 POST …/uploaded     └──download──▶ worker ───┘
                                             │ convert in a child process
                    bucket: assets/<id>  ◀───┘
```

- `assets.web` gives the API and the dashboard. It does no CPU work, so a large video never makes a page slow.
- `assets.worker` processes two files at a time. It makes three attempts, then the status is `failed`.
- The bucket is private. A link to a file ends after 15 minutes.
- The bucket keeps an original in `incoming/` only until the processing ends.

| Status | Meaning | Next |
|---|---|---|
| `uploading` | The browser sends the file | `processing`, or removed after 24 hours |
| `processing` | The worker makes the copy | `ready` or `failed` |
| `ready` | The member can view and download the copy | |
| `failed` | The file is damaged, or the storage did not answer | |

## Code

| Path | Responsibility |
|---|---|
| `assets/asset.py` | The rules of an asset. It imports no framework |
| `assets/store.py`, `assets/migrations/` | The table |
| `assets/bucket.py` | The adapter for S3 |
| `assets/web.py` | The routes and the form of an error |
| `assets/worker.py`, `assets/convert.py`, `assets/webp.py` | The processing and the cleanup |
| `dashboard/src/api.ts` | The calls to the server |
| `dashboard/src/queries.ts` | The request cache |
