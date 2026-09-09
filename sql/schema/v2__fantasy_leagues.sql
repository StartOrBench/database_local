create table if not exists fantasy_leagues
(
    league_id bigint generated always as identity primary key,

    external_id bigint,
    provider varchar(20) not null default 'SOB',

    commissioner_id uuid,
    season int not null,
    league_name varchar(100) not null,

    visibility varchar(20) not null,
    join_policy varchar(30) not null,

    roster_size int not null,
    num_teams int not null,
    current_week int,

    league_rules jsonb not null,
    draft_id bigint,

    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),

    constraint chk_visibility
        check (visibility in ('PRIVATE', 'PUBLIC')),

    constraint chk_join_policy
        check (join_policy in ('OPEN', 'COMMISSIONER_INVITE')),

    constraint uq_provider_league
        unique (provider, external_id, season)
);