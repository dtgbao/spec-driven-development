CREATE TABLE assets (
  seq        INTEGER PRIMARY KEY AUTOINCREMENT, -- the order of the list and of the queue
  id         TEXT    NOT NULL UNIQUE,
  owner_id   TEXT    NOT NULL,
  upload_id  TEXT    NOT NULL,
  name       TEXT    NOT NULL CHECK (length(name) > 0),
  kind       TEXT    NOT NULL CHECK (kind IN ('image', 'video')),
  size       INTEGER NOT NULL CHECK (size > 0),
  created_at INTEGER NOT NULL,
  status     TEXT    NOT NULL CHECK (status IN ('uploading', 'processing', 'ready', 'failed')),
  attempts   INTEGER NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 3),
  retry_at   INTEGER NOT NULL DEFAULT 0,
  claimed    INTEGER NOT NULL DEFAULT 0 CHECK (claimed IN (0, 1)),
  reason     TEXT,
  UNIQUE (owner_id, upload_id),
  CHECK ((status = 'failed') = (reason IS NOT NULL))
) STRICT;

CREATE INDEX assets_of_owner ON assets (owner_id, seq);
CREATE INDEX assets_not_done ON assets (status, seq) WHERE status IN ('uploading', 'processing');
