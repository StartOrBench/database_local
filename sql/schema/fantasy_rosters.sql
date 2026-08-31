create table if not exists fantasy_rosters(
    id serial primary key,
    roster_id uuid not null,
    player_id uuid,
    def_id uuid,
    is_starter bool not null,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_playerid
        foreign key (player_id) references nfl_player_info(player_id),
    constraint fk_defid
        foreign key (def_id) references nfl_defenses(def_id),
    constraint fk_rosterid
        foreign key (roster_id) references fantasy_team_info(user_team_id),
    constraint uq_roster_player
        unique (roster_id, player_id)
);

create unique index if not exists uq_roster_def
      on fantasy_rosters (roster_id, def_id)
      where def_id is not null;