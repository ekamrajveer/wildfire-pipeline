-- Raw layer: keep exactly what the source sent. Never edit these rows.
-- A row is new only if its content changed, so re-running the job is safe.
CREATE TABLE IF NOT EXISTS raw_active_fires (
    content_hash  text PRIMARY KEY,
    properties    jsonb NOT NULL,
    geometry      jsonb,
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_seen_at  timestamptz NOT NULL DEFAULT now()
);

-- One row per run, so "did it run, and what did it get?" has an answer.
CREATE TABLE IF NOT EXISTS ingest_runs (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ran_at   timestamptz NOT NULL DEFAULT now(),
    fetched  integer NOT NULL,
    inserted integer NOT NULL
);
