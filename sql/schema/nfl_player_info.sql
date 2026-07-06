create table if not exists nfl_player_info(
    player_id UUID PRIMARY KEY,
    team_key text,
    number int ,
    first_name text ,
    last_name text ,
    full_name text ,
    position text ,
    pos_category text ,
    active bool ,
    status text ,
    height text ,
    weight int ,
    birthdate date ,
    experience int ,
    headshot_url text,
    college text,
    draft_yr int,
    draft_rd int,
    draft_pick int,
    draft_team text,
    created_at     TIMESTAMPTZ  DEFAULT now(),
    updated_at     TIMESTAMPTZ  DEFAULT now(),
    constraint fk_player_id
        foreign key(player_id) references nfl_player_id_link(player_id),
    constraint fk_teamkey
        foreign key(team_key) references nfl_team_info(team_key)
);
