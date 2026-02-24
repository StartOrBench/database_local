create table if not exists sob_user_teams
(
    user_team_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sob_user_id  int not null,
    league_id    int not null,
    roster_id    int not null,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    constraint fk_leagueid
        foreign key (league_id) references fantasy_leagues (league_id),
    constraint fk_rosterid
        foreign key (roster_id) references user_teams_rosters (roster_id),
    constraint fk_sobuserid
        foreign key (sob_user_id) references sob_users(user_id),
    primary key (sob_user_id, user_team_id)
);

