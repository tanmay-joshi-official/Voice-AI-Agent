CREATE TABLE IF NOT EXISTS customers (
  customer_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  phone TEXT NOT NULL UNIQUE,
  preferred_language TEXT NOT NULL DEFAULT 'en'
);

CREATE TABLE IF NOT EXISTS technicians (
  technician_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  specialties TEXT[] NOT NULL DEFAULT '{}',
  active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS visits (
  visit_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES customers(customer_id),
  technician_id TEXT REFERENCES technicians(technician_id),
  appliance TEXT NOT NULL,
  scheduled_at TIMESTAMPTZ NOT NULL,
  status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS waiting_list (
  waiting_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES customers(customer_id),
  appliance TEXT NOT NULL,
  preferred_slot TIMESTAMPTZ NOT NULL,
  priority TEXT NOT NULL DEFAULT 'normal'
);

CREATE TABLE IF NOT EXISTS call_responses (
  call_id TEXT PRIMARY KEY,
  visit_id TEXT NOT NULL REFERENCES visits(visit_id),
  response_type TEXT NOT NULL,
  raw_value TEXT NOT NULL,
  source TEXT NOT NULL,
  received_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS final_schedule (
  schedule_id TEXT PRIMARY KEY,
  visit_id TEXT REFERENCES visits(visit_id),
  technician_id TEXT NOT NULL REFERENCES technicians(technician_id),
  slot_start TIMESTAMPTZ NOT NULL,
  status TEXT NOT NULL,
  reason TEXT NOT NULL,
  source_id TEXT,
  customer_name TEXT,
  source TEXT NOT NULL DEFAULT 'visit',
  UNIQUE (technician_id, slot_start)
);

ALTER TABLE final_schedule
  ADD COLUMN IF NOT EXISTS source_id TEXT,
  ADD COLUMN IF NOT EXISTS customer_name TEXT,
  ADD COLUMN IF NOT EXISTS source TEXT NOT NULL DEFAULT 'visit';

CREATE TABLE IF NOT EXISTS call_events (
  event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  call_id TEXT NOT NULL,
  case_number INTEGER,
  event_type TEXT NOT NULL,
  state TEXT NOT NULL,
  outcome TEXT,
  raw_value TEXT,
  transcript JSONB NOT NULL DEFAULT '[]'::jsonb,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS call_events_call_id_idx ON call_events(call_id);
CREATE INDEX IF NOT EXISTS call_events_outcome_idx ON call_events(outcome);

CREATE TABLE IF NOT EXISTS extracted_details (
  call_id TEXT PRIMARY KEY,
  case_number INTEGER,
  raw_text TEXT NOT NULL,
  input_type TEXT NOT NULL,
  details JSONB NOT NULL,
  transcript JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS decision_logs (
  decision_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id TEXT NOT NULL,
  visit_id TEXT NOT NULL,
  decision TEXT NOT NULL,
  handoff_required BOOLEAN NOT NULL DEFAULT FALSE,
  reason TEXT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS opt_outs (
  visit_id TEXT PRIMARY KEY,
  customer_name TEXT NOT NULL,
  reason TEXT NOT NULL,
  opted_out_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS decision_logs_run_id_idx ON decision_logs(run_id);
CREATE INDEX IF NOT EXISTS decision_logs_handoff_idx ON decision_logs(handoff_required);

