-- Optional durable note storage for multi-service deployments such as Render,
-- where a persistent disk cannot be shared between the web service and worker.
CREATE TABLE notes (
 owner_id uuid NOT NULL REFERENCES owners(id) ON DELETE CASCADE,
 name text NOT NULL CHECK(name ~ '^[A-Za-z0-9][A-Za-z0-9_-]{0,79}\.md$'),
 content text NOT NULL CHECK(length(content) BETWEEN 1 AND 20000),
 sha256 text NOT NULL CHECK(sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(owner_id,name)
);
CREATE INDEX notes_owner_idx ON notes(owner_id,created_at DESC);
