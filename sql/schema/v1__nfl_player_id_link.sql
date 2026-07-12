create table if not exists nfl_player_id_link
(
    player_id uuid primary key default gen_random_uuid(),
    mfl_id bigint,
    sportradar_id uuid,
    fantasypros_id bigint,
    gsis_id text,
    pff_id bigint,
    sleeper_id bigint,
    nfl_id bigint,
    espn_id bigint,
    yahoo_id bigint,
    cbs_id bigint,
    pfr_id text,
    cfbref_id text,
    rotowire_id bigint,
    rotoworld_id bigint,
    stats_id bigint,
    fantasy_data_id bigint,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);