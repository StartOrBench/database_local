create table if not exists nfl_defenses
(
    def_id    uuid primary key default gen_random_uuid(),
    team_abbr varchar(3) not null,
    constraint fk_teamabbr
        foreign key (team_abbr) references nfl_team_info(team_key),
    constraint uq_team_abbr
        unique (team_abbr)
);