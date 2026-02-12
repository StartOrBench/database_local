create table if not exists nfl_players(
    player_id int primary key,
    team_key varchar(3) references nfl_teams(team_key),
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
    headshot_url varchar(200) not null
)