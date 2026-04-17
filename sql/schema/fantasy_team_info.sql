create table if not exists fantasy_team_info
(
    user_team_id UUID unique default gen_random_uuid(),
    user_id  uuid not null,
    league_id    bigint not null,
    tot_points     int not null,
    wins           int not null,
    losses         int not null,
    team_name       varchar(255) not null,
    owner_name      varchar(255) not null,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_leagueid
        foreign key (league_id) references fantasy_leagues(league_id),
    constraint fk_userid
        foreign key (user_id) references users(user_id),
    primary key (user_id, user_team_id)
);

