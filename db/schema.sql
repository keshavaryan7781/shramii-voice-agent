DROP TABLE IF EXISTS schedule, call_responses, waiting_list, visits, technicians, customers CASCADE;

CREATE TABLE customers (
    id           INT PRIMARY KEY,
    name         TEXT NOT NULL,
    phone        TEXT NOT NULL UNIQUE,
    language     TEXT NOT NULL DEFAULT 'en' CHECK (language IN ('en', 'hi')),
    do_not_call  BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE technicians (
    id    INT PRIMARY KEY,
    name  TEXT NOT NULL
);

CREATE TABLE visits (
    id           SERIAL PRIMARY KEY,
    customer_id  INT NOT NULL REFERENCES customers(id),
    appliance    TEXT NOT NULL,
    problem      TEXT,
    landmark     TEXT,
    status       TEXT NOT NULL DEFAULT 'booked'
                 CHECK (status IN ('booked', 'confirmed', 'rescheduled', 'cancelled', 'needs_human', 'provisional'))
);

CREATE TABLE waiting_list (
    id               INT PRIMARY KEY,
    customer_id      INT NOT NULL REFERENCES customers(id),
    appliance        TEXT NOT NULL,
    problem          TEXT NOT NULL,
    preferred_slots  TEXT[] NOT NULL,
    joined_at        TIMESTAMPTZ NOT NULL,
    status           TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'scheduled'))
);

CREATE TABLE call_responses (
    id          SERIAL PRIMARY KEY,
    visit_id    INT NOT NULL REFERENCES visits(id),
    attempt     INT NOT NULL,
    response    TEXT NOT NULL CHECK (response IN ('confirm', 'cancel', 'reschedule', 'wrong_key', 'no_answer', 'speech')),
    raw_input   TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE schedule (
    visit_id       INT PRIMARY KEY REFERENCES visits(id),
    technician_id  INT NOT NULL REFERENCES technicians(id),
    visit_date     DATE NOT NULL,
    slot           TEXT NOT NULL CHECK (slot IN ('09-11', '11-13', '14-16', '16-18')),
    status         TEXT NOT NULL DEFAULT 'booked'
                   CHECK (status IN ('booked', 'confirmed', 'on_hold', 'provisional')),
    reason         TEXT,
    CONSTRAINT no_double_booking UNIQUE (technician_id, visit_date, slot)
);
