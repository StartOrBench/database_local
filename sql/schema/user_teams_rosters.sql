create table if not exists user_teams_rosters(
    roster_id uuid primary key default gen_random_uuid(),
    player_id uuid not null,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_playerid
        foreign key (player_id) references nfl_players(player_id)
)