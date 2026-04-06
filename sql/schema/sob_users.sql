create table if not exists sob_users
(
        user_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        email          TEXT NOT NULL,
        first_name     TEXT NOT NULL,
        last_name      TEXT NOT NULL,
        username       TEXT unique NOT NULL,
        password       TEXT NOT NULL,

        -- For logging purposes
        created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
