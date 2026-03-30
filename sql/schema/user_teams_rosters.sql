create table if not exists user_teams_rosters(
    roster_id uuid not null,
    player_id uuid not null,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_playerid
        foreign key (player_id) references nfl_players(player_id),
    constraint fk_rosterid
        foreign key (roster_id) references sob_user_teams(user_team_id),
    primary key (roster_id, player_id)
);