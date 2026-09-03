create type join_policy as enum('OPEN', 'COMMISSIONER_INVITE');
create type visibility as enum('PRIVATE', 'PUBLIC');
create type roster_preset as enum('STANDARD', 'SUPERFLEX');
create type scoring_preset as enum('STANDARD', 'HALF_PPR', 'FULL_PPR');

create table if not exists fantasy_leagues(
    league_id uuid primary key default gen_random_uuid(),
    provider text not null, -- sob | sleeper | espn
    provider_league_id bigint, -- 3rd party, if applies
    season int not null,
    league_name varchar(100) not null,
    roster_size int not null,
    num_teams int not null,
    join_policy join_policy,
    visibility visibility,
    commissioner_team_name text,
    current_week int,
    roster_preset roster_preset,
    scoring_preset scoring_preset,
    draft_id bigint,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint uq_provider_league
        unique (provider, provider_league_id, season)
);