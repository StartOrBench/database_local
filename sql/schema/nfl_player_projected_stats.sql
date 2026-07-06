create table if not exists nfl_player_projected_stats
(
    player_id uuid,
    season int,
    week int,
    actual_points numeric,
    proj_points numeric,

    foreign key (player_id) references nfl_player_info(player_id),
    primary key (player_id, season, week)
)