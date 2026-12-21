-- Additive BharatGen Document Intelligence records. Original assets, raw model
-- reads, normalized fields, verification checks, automatic decisions and human
-- corrections remain separate and owner/project scoped.
CREATE TABLE document_jobs (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_id uuid NOT NULL REFERENCES owners(id),
 project_id uuid NOT NULL,
 original_filename text NOT NULL CHECK(length(original_filename) BETWEEN 1 AND 255),
 media_type text NOT NULL CHECK(media_type IN ('image/png','image/jpeg','application/pdf')),
 size_bytes integer NOT NULL CHECK(size_bytes BETWEEN 1 AND 10485760),
 sha256 text NOT NULL CHECK(sha256 ~ '^[a-f0-9]{64}$'),
 status text NOT NULL DEFAULT 'queued'
  CHECK(status IN ('queued','running','succeeded','failed','cancelled')),
 stage text NOT NULL DEFAULT 'queued',
 adapter_kind text NOT NULL DEFAULT 'unconfigured',
 model_id text NOT NULL DEFAULT '',
 model_revision text NOT NULL DEFAULT '',
 prompt_version text NOT NULL DEFAULT 'final-total-v1',
 page_count integer NOT NULL DEFAULT 0 CHECK(page_count>=0),
 processing_ms integer CHECK(processing_ms IS NULL OR processing_ms>=0),
 error text,
 human_corrected boolean NOT NULL DEFAULT false,
 duplicate_of uuid,
 lease_token uuid,
 lease_until timestamptz,
 attempts integer NOT NULL DEFAULT 0,
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 completed_at timestamptz,
 UNIQUE(id,owner_id),
 FOREIGN KEY(project_id,owner_id) REFERENCES projects(id,owner_id),
 FOREIGN KEY(duplicate_of,owner_id) REFERENCES document_jobs(id,owner_id)
);
CREATE INDEX document_jobs_owner_idx ON document_jobs(owner_id,project_id,created_at DESC);
CREATE INDEX document_jobs_queue_idx ON document_jobs(status,created_at);

CREATE TABLE document_assets (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 job_id uuid NOT NULL,
 owner_id uuid NOT NULL,
 kind text NOT NULL CHECK(kind IN ('original','page')),
 page_number integer NOT NULL DEFAULT 0 CHECK(page_number>=0),
 media_type text NOT NULL CHECK(media_type IN ('image/png','image/jpeg','application/pdf')),
 sha256 text NOT NULL CHECK(sha256 ~ '^[a-f0-9]{64}$'),
 width integer CHECK(width IS NULL OR width>0),
 height integer CHECK(height IS NULL OR height>0),
 data bytea NOT NULL CHECK(octet_length(data) BETWEEN 1 AND 10485760),
 created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(job_id,kind,page_number),
 FOREIGN KEY(job_id,owner_id) REFERENCES document_jobs(id,owner_id) ON DELETE CASCADE
);
CREATE INDEX document_assets_job_idx ON document_assets(job_id,kind,page_number);

CREATE TABLE document_reads (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 job_id uuid NOT NULL,
 owner_id uuid NOT NULL,
 phase text NOT NULL CHECK(phase IN ('full','focused')),
 page_number integer NOT NULL CHECK(page_number>0),
 crop jsonb,
 adapter_kind text NOT NULL,
 model_id text NOT NULL,
 model_revision text NOT NULL,
 prompt_version text NOT NULL,
 raw_response text NOT NULL,
 parsed jsonb,
 parse_error text,
 latency_ms integer NOT NULL DEFAULT 0 CHECK(latency_ms>=0),
 created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(job_id,owner_id) REFERENCES document_jobs(id,owner_id) ON DELETE CASCADE
);
CREATE INDEX document_reads_job_idx ON document_reads(job_id,created_at);

CREATE TABLE document_extractions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 job_id uuid NOT NULL,
 owner_id uuid NOT NULL,
 field_name text NOT NULL,
 raw_value text,
 normalized_value text,
 currency text,
 page_number integer,
 bbox jsonb,
 evidence_text text,
 created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(job_id,owner_id) REFERENCES document_jobs(id,owner_id) ON DELETE CASCADE
);
CREATE INDEX document_extractions_job_idx ON document_extractions(job_id,created_at);

CREATE TABLE document_checks (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 job_id uuid NOT NULL,
 owner_id uuid NOT NULL,
 code text NOT NULL,
 status text NOT NULL CHECK(status IN ('pass','fail','warn','not_applicable')),
 message text NOT NULL,
 details jsonb NOT NULL DEFAULT '{}',
 created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(job_id,owner_id) REFERENCES document_jobs(id,owner_id) ON DELETE CASCADE
);
CREATE INDEX document_checks_job_idx ON document_checks(job_id,created_at);

CREATE TABLE document_decisions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 job_id uuid NOT NULL,
 owner_id uuid NOT NULL,
 status text NOT NULL CHECK(status IN ('ACCEPT','REVIEW','ABSTAIN')),
 field_name text NOT NULL DEFAULT 'grand_total',
 normalized_value text,
 currency text,
 reason text NOT NULL,
 evidence jsonb NOT NULL DEFAULT '{}',
 created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(id,owner_id),
 FOREIGN KEY(job_id,owner_id) REFERENCES document_jobs(id,owner_id) ON DELETE CASCADE
);
CREATE INDEX document_decisions_job_idx ON document_decisions(job_id,created_at);

CREATE TABLE document_reviews (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 job_id uuid NOT NULL,
 owner_id uuid NOT NULL,
 decision_id uuid NOT NULL,
 action text NOT NULL CHECK(action IN ('accept','correct','reject')),
 corrected_value text,
 corrected_currency text,
 note text NOT NULL DEFAULT '',
 created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(job_id,owner_id) REFERENCES document_jobs(id,owner_id) ON DELETE CASCADE,
 FOREIGN KEY(decision_id,owner_id) REFERENCES document_decisions(id,owner_id)
);
CREATE INDEX document_reviews_job_idx ON document_reviews(job_id,created_at);

CREATE TABLE document_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 job_id uuid NOT NULL,
 owner_id uuid NOT NULL,
 kind text NOT NULL,
 payload jsonb NOT NULL DEFAULT '{}',
 created_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(job_id,owner_id) REFERENCES document_jobs(id,owner_id) ON DELETE CASCADE
);
CREATE INDEX document_events_job_idx ON document_events(job_id,id);

CREATE TABLE document_worker_heartbeats (
 id text PRIMARY KEY,
 seen_at timestamptz NOT NULL DEFAULT now()
);
