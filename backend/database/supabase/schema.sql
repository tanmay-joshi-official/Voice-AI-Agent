CREATE TABLE customers (
  customer_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  phone TEXT NOT NULL UNIQUE,
  preferred_language TEXT NOT NULL DEFAULT 'en'
);

CREATE TABLE technicians (
  technician_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  specialties TEXT[] NOT NULL DEFAULT '{}',
  active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE visits (
  visit_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NOT NULL REFERENCES customers(customer_id),
  technician_id TEXT REFERENCES technicians(technician_id),
  appliance TEXT NOT NOT NULL,
  scheduled_at TIMESTAMPTZ NOT NOT NULL,
  status TEXT NOT NOT NULL
);

CREATE TABLE waiting_list (
  waiting_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES customers(customer_id),
  appliance TEXT NOT NULL,
  preferred_slot TIMESTAMPTZ NOT NOT NULL,
  priority TEXT NOT NULL DEFAULT 'normal'
);

CREATE TABLE call_responses (
  call_id TEXT PRIMARY KEY,
  visit_id TEXT NOT NOT NULL REFERENCES visits(visit_id),
  response_type TEXT NOT NOT NULL,
  raw_value TEXT NOT NULL,
  source TEXT NOT NULL,
  received_at TIMESTAMPTZ NOT NOT NULL
);

CREATE TABLE final_schedule (
  schedule_id TEXT PRIMARY KEY,
  visit_id TEXT REFERENCES visits(visit_id),
  technician_id TEXT NOT NULL REFERENCES technicians(technician_id),
  slot_start TIMESTAMPTZ NOT NULL,
  status TEXT NOT NULL,
  reason TEXT NOT NULL,
  UNIQUE (technician_id, slot_start)
);

CREATE TABLE call_events (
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

CREATE INDEX call_events_call_id_idx ON call_events(call_id);
CREATE INDEX call_events_outcome_idx ON call_events(outcome);

CREATE TABLE extracted_details (
  call_id TEXT PRIMARY KEY,
  case_number INTEGER,
  raw_text TEXT NOT NULL,
  input_type TEXT NOT NOT NULL,
  details JSONB NOT NULL,
  transcript JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

