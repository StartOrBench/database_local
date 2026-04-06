create table if not exists user_teams_rosters(
    id serial primary key,
    roster_id uuid not null,
    player_id uuid,
    def_id uuid,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_playerid
        foreign key (player_id) references nfl_players(player_id),
    constraint fk_defid
        foreign key (def_id) references nfl_defenses(def_id),
    constraint fk_rosterid
        foreign key (roster_id) references sob_user_teams(user_team_id),
    constraint uq_player_def
        unique (player_id, def_id)
);