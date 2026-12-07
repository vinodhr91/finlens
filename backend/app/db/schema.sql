-- FinLens schema for Supabase Postgres. Paste into the Supabase SQL editor, or let the API create it on startup.
-- Generated from backend/app/db/tables.py.

CREATE TABLE IF NOT EXISTS audit_log (
	id SERIAL NOT NULL, 
	ticker VARCHAR(12) NOT NULL, 
	lens VARCHAR(16) NOT NULL, 
	mode VARCHAR(12) NOT NULL, 
	retrieval_backend VARCHAR(20) NOT NULL, 
	response JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_audit_log_ticker ON audit_log (ticker);

CREATE TABLE IF NOT EXISTS eval_run (
	id SERIAL NOT NULL, 
	commit_sha VARCHAR(40), 
	math_correct INTEGER NOT NULL, 
	math_total INTEGER NOT NULL, 
	retrieval_hits INTEGER NOT NULL, 
	retrieval_total INTEGER NOT NULL, 
	compliance_hits INTEGER NOT NULL, 
	human_agreement FLOAT, 
	reviewed_count INTEGER NOT NULL, 
	details JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);


CREATE TABLE IF NOT EXISTS golden_case (
	id SERIAL NOT NULL, 
	kind VARCHAR(12) NOT NULL, 
	payload JSON NOT NULL, 
	origin VARCHAR(40) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS ix_golden_case_kind ON golden_case (kind);

CREATE TABLE IF NOT EXISTS snapshot_cache (
	key VARCHAR(40) NOT NULL, 
	payload JSON NOT NULL, 
	fetched_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (key)
);


CREATE TABLE IF NOT EXISTS metric_result (
	id SERIAL NOT NULL, 
	audit_id INTEGER NOT NULL, 
	ticker VARCHAR(12) NOT NULL, 
	lens VARCHAR(16) NOT NULL, 
	metric_key VARCHAR(40) NOT NULL, 
	value FLOAT, 
	display VARCHAR(80) NOT NULL, 
	formula VARCHAR(200) NOT NULL, 
	period VARCHAR(120) NOT NULL, 
	source VARCHAR(80) NOT NULL, 
	inputs JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(audit_id) REFERENCES audit_log (id)
);

CREATE INDEX IF NOT EXISTS ix_metric_result_audit_id ON metric_result (audit_id);

CREATE TABLE IF NOT EXISTS retrieval_log (
	id SERIAL NOT NULL, 
	audit_id INTEGER NOT NULL, 
	lens VARCHAR(16) NOT NULL, 
	metric_key VARCHAR(40) NOT NULL, 
	query TEXT NOT NULL, 
	chunk_ids JSON NOT NULL, 
	similarities JSON NOT NULL, 
	backend VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(audit_id) REFERENCES audit_log (id)
);

CREATE INDEX IF NOT EXISTS ix_retrieval_log_audit_id ON retrieval_log (audit_id);

CREATE TABLE IF NOT EXISTS review_item (
	id SERIAL NOT NULL, 
	audit_id INTEGER NOT NULL, 
	metric_result_id INTEGER NOT NULL, 
	retrieval_log_id INTEGER, 
	reason VARCHAR(80) NOT NULL, 
	state VARCHAR(12) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(audit_id) REFERENCES audit_log (id), 
	FOREIGN KEY(metric_result_id) REFERENCES metric_result (id), 
	FOREIGN KEY(retrieval_log_id) REFERENCES retrieval_log (id)
);

CREATE INDEX IF NOT EXISTS ix_review_item_audit_id ON review_item (audit_id);
CREATE INDEX IF NOT EXISTS ix_review_item_state ON review_item (state);

CREATE TABLE IF NOT EXISTS human_review (
	id SERIAL NOT NULL, 
	review_item_id INTEGER NOT NULL, 
	reviewer VARCHAR(80) NOT NULL, 
	math_check VARCHAR(20) NOT NULL, 
	filing_value FLOAT, 
	retrieval_checks JSON NOT NULL, 
	wording_check VARCHAR(20) NOT NULL, 
	notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(review_item_id) REFERENCES review_item (id)
);

CREATE INDEX IF NOT EXISTS ix_human_review_review_item_id ON human_review (review_item_id);

-- Supabase exposes tables through its REST API. FinLens talks to Postgres directly,
-- so turn on row level security with no policies to keep these tables private.
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE eval_run ENABLE ROW LEVEL SECURITY;
ALTER TABLE golden_case ENABLE ROW LEVEL SECURITY;
ALTER TABLE snapshot_cache ENABLE ROW LEVEL SECURITY;
ALTER TABLE metric_result ENABLE ROW LEVEL SECURITY;
ALTER TABLE retrieval_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE review_item ENABLE ROW LEVEL SECURITY;
ALTER TABLE human_review ENABLE ROW LEVEL SECURITY;
