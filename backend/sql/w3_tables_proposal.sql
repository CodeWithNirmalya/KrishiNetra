-- PROPOSAL for the two tables W3 owns. Share with W2 so migrations live in one place.
-- W2 owns detections / devices / push_subscriptions; W3 reads them.
CREATE TABLE IF NOT EXISTS clusters (
  id            SERIAL PRIMARY KEY,
  disease       TEXT NOT NULL,
  crop          TEXT NOT NULL,
  centre        GEOGRAPHY(Point, 4326) NOT NULL,   -- centroid of ~1 km grid cells, not exact GPS
  radius_km     REAL NOT NULL,
  n_cases       INT  NOT NULL,
  n_farmers     INT  NOT NULL,
  avg_severity  REAL NOT NULL,
  detection_ids INT[] NOT NULL,
  status        TEXT NOT NULL CHECK (status IN ('pending','confirmed','dismissed')),
  simulated     BOOLEAN NOT NULL DEFAULT FALSE,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_case_at  TIMESTAMPTZ NOT NULL,
  reviewed_by   TEXT,
  reviewed_at   TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS clusters_status_idx ON clusters(status);
CREATE INDEX IF NOT EXISTS clusters_centre_gix ON clusters USING GIST (centre);

CREATE TABLE IF NOT EXISTS alerts (
  id         SERIAL PRIMARY KEY,
  cluster_id INT NOT NULL REFERENCES clusters(id),
  title      TEXT NOT NULL,
  body       TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
