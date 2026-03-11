create table if not exists nfl_players(
    player_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sleeper_id int not null,
    team_key varchar(3) not null,
    number int not null,
    first_name varchar(40) not null,
    last_name varchar(40) not null,
    full_name varchar(80) not null,
    position varchar(3) not null,
    pos_category varchar(3) not null,
    active bool not null,
    status varchar(20) not null,
    height varchar(5) not null,
    weight int not null,
    birthdate date not null,
    experience int not null,
    headshot_url varchar(200) not null,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_teamkey
        foreign key(team_key) references nfl_teams(team_key)
);