import nfl_data_py as nfl
import pandas as pd

# #IDS
player_ids = nfl.import_ids()
id_df = pd.DataFrame(player_ids)
id_df = id_df[['name', 'gsis_id', 'sleeper_id', 'sportradar_id', 'yahoo_id', 'espn_id', 'mfl_id', 'nfl_id', 'fantasy_data_id',
               'pfr_id', 'rotowire_id', 'pff_id']]
id_df = id_df.rename(columns={'gsis_id': 'nfl_py_id'})

id_df.to_csv('csv/nfl_player_ids.csv', index=False)

#WEEKLY STATS
weekly_player_data = nfl.import_weekly_data(years = [2021, 2022, 2023, 2024],
                                            columns = ['player_id', 'player_name', 'position', 'position_group',
                                                        'recent_team', 'season', 'week', 'season_type', 'opponent_team',
                                                        'completions', 'attempts', 'passing_yards', 'passing_tds', 'interceptions', 'sacks',
                                                        'sack_yards', 'sack_fumbles', 'sack_fumbles_lost', 'passing_air_yards',
                                                       'passing_yards_after_catch', 'passing_first_downs', 'passing_epa',
                                                       'passing_2pt_conversions', 'pacr', 'dakota', 'carries', 'rushing_yards',
                                                       'rushing_tds', 'rushing_fumbles', 'rushing_fumbles_lost',
                                                       'rushing_first_downs', 'rushing_epa', 'rushing_2pt_conversions',
                                                       'receptions', 'targets', 'receiving_yards', 'receiving_tds',
                                                       'receiving_fumbles', 'receiving_fumbles_lost', 'receiving_air_yards',
                                                       'receiving_yards_after_catch', 'receiving_first_downs', 'receiving_epa',
                                                       'receiving_2pt_conversions', 'racr', 'target_share', 'air_yards_share',
                                                       'wopr', 'special_teams_tds', 'fantasy_points', 'fantasy_points_ppr'],
                                            downcast = True)
stats_df = pd.DataFrame(weekly_player_data)
stats_df = stats_df.rename(columns={'player_id': 'nfl_py_id'})

stats_df.to_csv('csv/player_weekly_stats_21_24.csv', index=False)

#SEASON STATS
season_player_data = nfl.import_seasonal_data(years = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024])
season_df = pd.DataFrame(season_player_data)
season_df = season_df[['player_id', 'season', 'games', 'completions', 'attempts',
       'passing_yards', 'passing_tds', 'interceptions', 'sacks', 'sack_yards',
       'sack_fumbles', 'sack_fumbles_lost', 'passing_air_yards',
       'passing_yards_after_catch', 'passing_first_downs', 'passing_epa',
       'passing_2pt_conversions', 'pacr', 'dakota', 'carries', 'rushing_yards',
       'rushing_tds', 'rushing_fumbles', 'rushing_fumbles_lost',
       'rushing_first_downs', 'rushing_epa', 'rushing_2pt_conversions',
       'receptions', 'targets', 'receiving_yards', 'receiving_tds',
       'receiving_fumbles', 'receiving_fumbles_lost', 'receiving_air_yards',
       'receiving_yards_after_catch', 'receiving_first_downs', 'receiving_epa',
       'receiving_2pt_conversions', 'racr', 'target_share', 'air_yards_share',
       'wopr_x', 'special_teams_tds', 'fantasy_points', 'fantasy_points_ppr',
        'tgt_sh', 'ay_sh', 'yac_sh', 'ry_sh', 'rtd_sh',
       'rfd_sh', 'dom', 'ppr_sh']]
season_df = season_df.rename(columns={'wopr_x': 'wopr', 'tgt_sh': 'target_share',
                                      'ay_sh': 'air_yards_share', 'yac_sh':'yac_share',
                                      'ry_sh': 'receiving_yards_share', 'rtd_sh':'receiving_tds_share',
                                        'rfd_sh':'receiving_first_down_share', 'ppr_sh':"fantasy_ppr_share"})
season_df.to_csv('csv/player_season_stats_15_24.csv', index=False)