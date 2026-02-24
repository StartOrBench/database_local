create table if not exists nfl_teams(
    team_key varchar(3) primary key,
    team_id int not null,
    city varchar(40) not null,
    nickname varchar(40) not null,
    full_name varchar(60) not null,
    conference varchar(3) not null,
    division varchar(5) not null,
    bye_week int not null,
    head_coach varchar(50), --next 4 eventually become a fk
    off_coord varchar(50),
    def_coord varchar(50),
    st_coord varchar(50),
    off_scheme varchar(5) not null,
    def_scheme varchar(5) not null,
    color1 varchar(6) not null,
    color2 varchar(6) not null,
    color3 varchar(6),
    color4 varchar(6),
    logo_url varchar(200) not null,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    --,stadium_id int foreign key references(stadium)
);