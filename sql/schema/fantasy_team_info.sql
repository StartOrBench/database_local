create table if not exists fantasy_team_info
(
    user_team_id UUID default gen_random_uuid(),
    league_id    bigint not null,
    user_id  uuid,
    provider_team_id int,
    tot_points     numeric not null,
    wins           int not null,
    losses         int not null,
    team_name       varchar(255) not null,
    owner_name      varchar(255) not null,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint uq_user_league
        unique (user_id, league_id),
    constraint uq_league_provider
        unique (league_id, provider_team_id),
    constraint fk_leagueid
        foreign key (league_id) references fantasy_leagues(league_id),
    constraint fk_userid
        foreign key (user_id) references users(user_id) on delete set null,
    primary key (user_team_id)
);

