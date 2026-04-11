create table if not exists nfl_player_id_link
(
    player_id       UUID PRIMARY KEY,
    nfl_py_id       text,
    sleeper_id      int,
    sportradar_id   text,
    yahoo_id        int,
    espn_id         int,
    mfl_id          int,
    nfl_id          int,
    fantasy_data_id int,
    pfr_id          text,
    rotowire_id     int,
    pff_id          int,
    foreign key (player_id) references nfl_players (player_id)
);