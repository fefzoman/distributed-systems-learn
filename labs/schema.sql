CREATE TABLE ledger (
    opportunity text PRIMARY KEY,
    amount integer NOT NULL CHECK (amount > 0)
);
CREATE TABLE outbox (
    opportunity text PRIMARY KEY REFERENCES ledger,
    amount integer NOT NULL
);
CREATE TABLE consumed (
    opportunity text PRIMARY KEY,
    amount integer NOT NULL
);

CREATE FUNCTION accept_delivery(k text, proposed integer) RETURNS text
LANGUAGE plpgsql AS $$
DECLARE
    existing integer;
BEGIN
    INSERT INTO ledger VALUES (k, proposed) ON CONFLICT DO NOTHING;
    SELECT amount INTO STRICT existing FROM ledger WHERE opportunity = k;
    IF existing <> proposed THEN
        RETURN 'conflict';
    END IF;
    INSERT INTO outbox VALUES (k, existing) ON CONFLICT DO NOTHING;
    RETURN 'accepted:' || existing;
END;
$$;

CREATE TABLE generation (singleton boolean PRIMARY KEY CHECK (singleton), token integer NOT NULL);
INSERT INTO generation VALUES (true, 1);

CREATE FUNCTION accept_fenced(k text, proposed integer, worker_token integer) RETURNS text
LANGUAGE plpgsql AS $$
DECLARE
    current_token integer;
BEGIN
    SELECT token INTO STRICT current_token FROM generation WHERE singleton FOR UPDATE;
    IF worker_token <> current_token THEN
        RETURN 'stale';
    END IF;
    RETURN accept_delivery(k, proposed);
END;
$$;
