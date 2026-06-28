create table if not exists nfl_player_info(
    player_id UUID PRIMARY KEY,
    team_key text not null,
    number int not null,
    first_name text not null,
    last_name text not null,
    full_name text not null,
    position text not null,
    pos_category text not null,
    active bool not null,
    status text not null,
    height text not null,
    weight int not null,
    birthdate date not null,
    experience int not null,
    headshot_url text,
    college text,
    draft_yr int,
    draft_rd int,
    draft_pick int,
    draft_team text,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_player_id
        foreign key(player_id) references nfl_player_id_link(player_id),
    constraint fk_teamkey
        foreign key(team_key) references nfl_team_info(team_key)
);
