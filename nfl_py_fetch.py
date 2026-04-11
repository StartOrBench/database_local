import nfl_data_py as nfl
import pandas as pd

player_ids = nfl.import_ids()
id_df = pd.DataFrame(player_ids)
id_df = id_df[['name', 'gsis_id', 'sleeper_id', 'sportradar_id', 'yahoo_id', 'espn_id', 'mfl_id', 'nfl_id', 'fantasy_data_id',
               'pfr_id', 'rotowire_id', 'pff_id']]
id_df = id_df.rename(columns={'gsis_id': 'nfl_py_id'})

id_df.to_csv('csv/nfl_player_ids.csv', index=False)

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

stats_df.to_csv('csv/player_stats_21_24.csv', index=False)
