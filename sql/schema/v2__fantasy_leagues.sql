create table if not exists fantasy_leagues(
    league_id uuid primary key default gen_random_uuid(),
    provider text not null, -- sob | sleeper | espn
    provider_league_id bigint, -- 3rd party, if applies
    season int not null,
    league_name varchar(100) not null,
    roster_size int not null,
    num_teams int not null,
    current_week int,
    league_rules int, --fk eventually
    draft_id bigint, --fk eventually
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint uq_provider_league
        unique (provider, provider_league_id, season)
);