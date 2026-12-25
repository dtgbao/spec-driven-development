CREATE TABLE invoices (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer text        NOT NULL,
    email    text        NOT NULL,
    cents    bigint      NOT NULL CHECK (cents > 0),
    created  timestamptz NOT NULL DEFAULT now()
);
