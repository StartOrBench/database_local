import os
from pathlib import Path
import pandas as pd
import ast
import logging

logger = logging.getLogger(__name__)

# TODO:
# documentation

# ------
# CONFIG
# ------
BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / 'csv'
JSON_DIR = BASE_DIR / 'json'

# ------
# IMPLEMENTATION
# ------

def clean_player_ids(df: pd.DataFrame) -> None:
    try:
        df = df[['mfl_id', 'sportradar_id', 'fantasypros_id', 'gsis_id', 'pff_id', 'sleeper_id', 'nfl_id', 'espn_id',
                 'yahoo_id', 'cbs_id', 'pfr_id', 'cfbref_id', 'rotowire_id', 'rotoworld_id', 'stats_id', 'fantasy_data_id']]
        int_cols = ['mfl_id', 'fantasypros_id', 'pff_id', 'sleeper_id', 'nfl_id', 'espn_id', 'yahoo_id',
                    'cbs_id', 'rotowire_id', 'rotoworld_id', 'stats_id', 'fantasy_data_id']
        df[int_cols] = df[int_cols].astype('Int64')
        df = df[~(df['fantasy_data_id'].duplicated(keep='first') & df['fantasy_data_id'].notna())]

    except Exception as e:
        logger.error(f'Error altering player ids dataframe: {e}. File not written and script continued. '
              f'Check file playerids.csv pulled from data_fetch.py')
        return

    try:
        if df.to_csv(CSV_DIR / 'nfl/playerids.csv', index=False) is None:
            logger.info('Player ids successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned player ids data: {e}. File not written and script continued.')
        pass

def clean_teams(df_nflpy: pd.DataFrame, df_sdio: pd.DataFrame) -> None:
    try:
        df_sdio = (df_sdio[['Key','TeamID','City','Name','FullName','Conference','Division','ByeWeek',
                  'HeadCoach','OffensiveCoordinator','DefensiveCoordinator','SpecialTeamsCoach',
                  'OffensiveScheme','DefensiveScheme','PrimaryColor','SecondaryColor','TertiaryColor',
                  'QuaternaryColor']]
              .rename(columns={'Key':'team_key','TeamID':'team_id','City':'city','Name':'nickname',
                               'FullName':'full_name', 'Conference':'conference','Division':'division',
                               'ByeWeek':'bye_week', 'HeadCoach':'head_coach','OffensiveCoordinator':'off_coord',
                               'DefensiveCoordinator':'def_coord','SpecialTeamsCoach':'st_coord',
                               'OffensiveScheme':'off_scheme','DefensiveScheme':'def_scheme', 'PrimaryColor':'color1',
                               'SecondaryColor':'color2', 'TertiaryColor':'color3','QuaternaryColor':'color4', 'team_workmark':'wordmark_url'})
              .fillna({'head_coach': '', 'off_coord': '', 'def_coord': '', 'st_coord': '', 'color3': '', 'color4': ''}))
        df_nflpy = df_nflpy[['team_abbr', 'team_logo_espn', 'team_wordmark']]
        df = ((df_sdio.merge(df_nflpy, left_on='team_key', right_on='team_abbr')
              .drop(['team_abbr', 'team_id'], axis=1))
              .rename(columns={'team_logo_espn':'logo_url', 'team_workmark':'workmark_url'}))
        df['bye_week'] = df['bye_week'].astype(int)

    except Exception as e:
        logger.error(f'Error altering nfl_teams dataframe: {e}. File unchanged and script continued.'
              f'Check if AllTeams.csv has been recently pulled from SportsDataIO via fetch_and_save.py')
        pass

    try:
        if df.to_csv(CSV_DIR / 'nfl/AllTeams.csv', index=False) is None:
            logger.info('NFL Teams successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned teams data: {e}. File not written and script continued.')
        pass

def clean_players(df_nflpy: pd.DataFrame, df_sdio: pd.DataFrame, df_ids: pd.DataFrame) -> None:
    try:
        df_sdio['BirthDate'] = (pd.to_datetime(df_sdio['BirthDate'])).dt.date
        df_sdio['BirthDate'] = df_sdio['BirthDate'].fillna('1900-01-01')
        df_sdio['Number'] = df_sdio['Number'].astype('Int64')
        df_sdio['Experience'] = df_sdio['Experience'].astype('Int64')
        df_sdio['FullName'] = df_sdio['FirstName'] + ' ' + df_sdio['LastName']
        df_sdio = (df_sdio[['PlayerID', 'Team', 'Number', 'FirstName', 'LastName', 'FullName', 'FantasyPosition', 'PositionCategory',
                  'Active', 'Status', 'Height', 'Weight', 'BirthDate', 'Experience']])\
            .rename(columns={'PlayerID':'sportsdataio_id', 'Team':'team_key', 'Number':'number', 'FirstName':'first_name',
                             'LastName':'last_name', 'FullName':'full_name', 'FantasyPosition':'position', 'PositionCategory':'pos_category',
                             'Active':'active', 'Status':'status', 'Height':'height', 'Weight':'weight', 'BirthDate':'birthdate',
                             'Experience':'experience'})
        df_sdio = df_sdio.drop_duplicates(subset='sportsdataio_id')

        df_nflpy = df_nflpy[['gsis_id', 'headshot', 'college_name', 'draft_year', 'draft_round', 'draft_pick', 'draft_team']]
        df_nflpy['college_name'] = df_nflpy['college_name'].str.split(';').str[0].str.strip()
        int_cols = ['draft_year', 'draft_round', 'draft_pick']
        df_nflpy[int_cols] = df_nflpy[int_cols].astype('Int64')

        df = (df_sdio.merge(df_ids[['gsis_id', 'fantasy_data_id']], left_on='sportsdataio_id', right_on='fantasy_data_id')
              .merge(df_nflpy, on='gsis_id')
              .drop(['gsis_id', 'fantasy_data_id'], axis=1))

    except Exception as e:
        logger.error(f'Error altering nfl_players dataframe: {e}. File unchanged and script continued. '
              f'Check if AllPlayers.csv has been recently pulled from SportsDataIO via fetch_and_save.py')
        pass

    try:
        if df.to_csv(CSV_DIR / 'nfl/AllPlayers.csv', index=False) is None:
            logger.info('NFL Players successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned players data: {e}. File not written and script continued.')
        pass

def clean_nfl_player_weekly_stats(df: pd.DataFrame) -> None:
    try:
        df = df.drop(columns=['player_name', 'headshot_url', 'player_display_name', 'position', 'position_group', 'gwfg_made', 'gwfg_att',
                              'gwfg_missed', 'gwfg_blocked', 'gwfg_distance', 'game_id'])
        int_cols = ['season', 'week', 'completions', 'attempts', 'passing_yards', 'passing_tds', 'passing_interceptions',
                 'sacks_suffered', 'sack_yards_lost', 'sack_fumbles', 'sack_fumbles_lost', 'passing_air_yards',
                 'passing_yards_after_catch', 'passing_first_downs', 'passing_2pt_conversions',
                 'carries', 'rushing_yards', 'rushing_tds', 'rushing_fumbles', 'rushing_fumbles_lost', 'rushing_first_downs',
                 'rushing_2pt_conversions', 'receptions', 'targets', 'receiving_yards', 'receiving_tds',
                 'receiving_fumbles', 'receiving_fumbles_lost', 'receiving_air_yards', 'receiving_yards_after_catch',
                 'receiving_first_downs', 'receiving_2pt_conversions', 'special_teams_tds',
                 'def_tackles_solo', 'def_tackles_with_assist', 'def_tackle_assists', 'def_tackles_for_loss',
                 'def_tackles_for_loss_yards', 'def_fumbles_forced', 'def_sack_yards', 'def_qb_hits', 'def_interceptions',
                 'def_interception_yards', 'def_pass_defended', 'def_tds', 'def_fumbles', 'def_safeties', 'misc_yards',
                 'fumble_recovery_own', 'fumble_recovery_yards_own', 'fumble_recovery_opp', 'fumble_recovery_yards_opp',
                 'fumble_recovery_tds', 'penalties', 'penalty_yards', 'punt_returns', 'punt_return_yards',
                 'kickoff_returns', 'kickoff_return_yards', 'fg_made', 'fg_att', 'fg_missed', 'fg_blocked', 'fg_long',
                 'fg_made_0_19', 'fg_made_20_29', 'fg_made_30_39', 'fg_made_40_49', 'fg_made_50_59', 'fg_made_60_',
                 'fg_missed_0_19', 'fg_missed_20_29', 'fg_missed_30_39', 'fg_missed_40_49', 'fg_missed_50_59', 'fg_missed_60_',
                 'fg_made_distance', 'fg_missed_distance', 'fg_blocked_distance', 'pat_made', 'pat_att', 'pat_missed', 'pat_blocked',
                 'passing_10', 'passing_16', 'passing_20', 'passing_40', 'rushing_10', 'rushing_12', 'rushing_20', 'rushing_40',
                 'receiving_10', 'receiving_16', 'receiving_20', 'receiving_40', 'fumbles_forced_by_opp', 'fumbles_not_forced',
                 'fumbles_out_of_bounds', 'fumbles_total', 'fumbles_lost_total', 'pt_att', 'pt_blocked', 'pt_long', 'pt_yards',
                 'pt_inside_20', 'pt_out_of_bounds', 'pt_downed', 'pt_touchback', 'pt_fair_caught', 'pt_returned',
                 'pt_return_yards', 'pt_return_tds', 'pt_net_yards']
        df[int_cols] = df[int_cols].fillna(0).astype(int)

        float_cols = ['passing_epa', 'passing_cpoe', 'pacr', 'rushing_epa', 'receiving_epa', 'racr', 'target_share',
                 'air_yards_share', 'wopr', 'def_sacks', 'fg_pct', 'pat_pct', 'fantasy_points', 'fantasy_points_ppr']
        df[float_cols] = df[float_cols].astype(float).round(2)

    except Exception as e:
        logger.error(f'Error altering weekly player stats dataframe: {e}. File unchanged and script continued. '
              f'Check file player_weekly_stats.csv pulled from data_fetch.py.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'nfl/player_weekly_stats.csv', index=False) is None:
            logger.info('Player weekly stats successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned player weekly stats data: {e}. File not written and script continued.')
        pass

def clean_nfl_player_season_stats(df: pd.DataFrame) -> None:
    try:
        df = df.drop(
            columns=['player_name', 'headshot_url', 'player_display_name', 'position', 'position_group', 'gwfg_made',
                     'gwfg_att', 'gwfg_missed', 'gwfg_blocked', 'gwfg_distance_list'])
        df = df.rename(columns={'recent_team': 'team'})
        int_cols = ['season', 'games', 'completions', 'attempts', 'passing_yards', 'passing_tds', 'passing_interceptions',
                    'sacks_suffered', 'sack_yards_lost', 'sack_fumbles', 'sack_fumbles_lost', 'passing_air_yards',
                    'passing_yards_after_catch', 'passing_first_downs', 'passing_2pt_conversions',
                    'carries', 'rushing_yards', 'rushing_tds', 'rushing_fumbles', 'rushing_fumbles_lost', 'rushing_first_downs',
                    'rushing_2pt_conversions', 'receptions', 'targets', 'receiving_yards', 'receiving_tds',
                    'receiving_fumbles', 'receiving_fumbles_lost', 'receiving_air_yards', 'receiving_yards_after_catch',
                    'receiving_first_downs', 'receiving_2pt_conversions', 'special_teams_tds',
                    'def_tackles_solo', 'def_tackles_with_assist', 'def_tackle_assists', 'def_tackles_for_loss',
                    'def_tackles_for_loss_yards', 'def_fumbles_forced', 'def_qb_hits', 'def_interceptions',
                    'def_interception_yards', 'def_pass_defended', 'def_tds', 'def_fumbles', 'def_safeties', 'misc_yards',
                    'fumble_recovery_own', 'fumble_recovery_yards_own', 'fumble_recovery_opp', 'fumble_recovery_yards_opp',
                    'fumble_recovery_tds', 'penalties', 'penalty_yards', 'punt_returns', 'punt_return_yards',
                    'kickoff_returns', 'kickoff_return_yards', 'fg_made', 'fg_att', 'fg_missed', 'fg_blocked', 'fg_long',
                    'fg_made_0_19', 'fg_made_20_29', 'fg_made_30_39', 'fg_made_40_49', 'fg_made_50_59', 'fg_made_60_',
                    'fg_missed_0_19', 'fg_missed_20_29', 'fg_missed_30_39', 'fg_missed_40_49', 'fg_missed_50_59', 'fg_missed_60_',
                    'fg_made_distance', 'fg_missed_distance', 'def_sack_yards', 'fg_blocked_distance', 'pat_made', 'pat_att', 'pat_missed', 'pat_blocked',
                    'passing_10', 'passing_16', 'passing_20', 'passing_40', 'rushing_10', 'rushing_12', 'rushing_20', 'rushing_40',
                    'receiving_10', 'receiving_16', 'receiving_20', 'receiving_40', 'fumbles_forced_by_opp', 'fumbles_not_forced',
                    'fumbles_out_of_bounds', 'fumbles_total', 'fumbles_lost_total', 'pt_att', 'pt_blocked', 'pt_long', 'pt_yards',
                    'pt_inside_20', 'pt_out_of_bounds', 'pt_downed', 'pt_touchback', 'pt_fair_caught', 'pt_returned',
                    'pt_return_yards', 'pt_return_tds', 'pt_net_yards']
        df[int_cols] = df[int_cols].fillna(0).astype(int)

        float_cols = ['passing_epa', 'passing_cpoe', 'pacr', 'rushing_epa', 'receiving_epa', 'racr', 'target_share',
                      'air_yards_share', 'wopr', 'def_sacks', 'fg_pct', 'pat_pct', 'fantasy_points',
                      'fantasy_points_ppr']
        df[float_cols] = df[float_cols].astype(float).round(2)

    except Exception as e:
        logger.error(f'Error altering player seasonal stats dataframe: {e}. File unchanged and script continued. '
              f'Check file player_seasonal_stats.csv pulled from data_fetch.py.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'nfl/player_seasonal_stats.csv', index=False) is None:
            logger.info('Player season stats successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned player seasonal stats data: {e}. File not written and script continued.')
        pass

def clean_nfl_team_weekly_stats(df: pd.DataFrame):
    try:
        df = df.drop(columns=['gwfg_made', 'gwfg_att', 'gwfg_missed', 'gwfg_blocked', 'gwfg_distance', 'game_id'])
        int_cols = ['season', 'week', 'completions', 'attempts', 'passing_yards', 'passing_tds', 'passing_interceptions',
                 'sacks_suffered', 'sack_yards_lost', 'sack_fumbles', 'sack_fumbles_lost', 'passing_air_yards',
                 'passing_yards_after_catch', 'passing_first_downs', 'passing_2pt_conversions',
                 'carries', 'rushing_yards', 'rushing_tds', 'rushing_fumbles', 'rushing_fumbles_lost', 'rushing_first_downs',
                 'rushing_2pt_conversions', 'receptions', 'targets', 'receiving_yards', 'receiving_tds',
                 'receiving_fumbles', 'receiving_fumbles_lost', 'receiving_air_yards', 'receiving_yards_after_catch',
                 'receiving_first_downs', 'receiving_2pt_conversions', 'special_teams_tds', 'def_sack_yards', 'timeouts', 'fg_long',
                 'passing_10', 'passing_16', 'passing_20', 'passing_40', 'rushing_10', 'rushing_12', 'rushing_20', 'rushing_40',
                 'receiving_10', 'receiving_16', 'receiving_20', 'receiving_40', 'fumbles_forced_by_opp', 'fumbles_not_forced',
                 'fumbles_out_of_bounds', 'fumbles_total', 'fumbles_lost_total', 'pt_att', 'pt_blocked', 'pt_long', 'pt_yards',
                 'pt_inside_20', 'pt_out_of_bounds', 'pt_downed', 'pt_touchback', 'pt_fair_caught', 'pt_returned',
                 'pt_return_yards', 'pt_return_tds', 'pt_net_yards']
        df[int_cols] = df[int_cols].fillna(0).astype(int)

        float_cols = ['passing_epa', 'passing_cpoe', 'rushing_epa', 'receiving_epa','def_sacks','fg_pct', 'pat_pct']
        df[float_cols] = df[float_cols].astype(float).round(2)

    except Exception as e:
        logger.error(f'Error altering weekly team stats dataframe: {e}. File unchanged and script continued. '
              f'Check file team_weekly_stats.csv pulled from data_fetch.py.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'nfl/team_weekly_stats.csv', index=False) is None:
            logger.info('Team weekly stats successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned team weekly stats data: {e}. File not written and script continued.')
        pass

def clean_nfl_team_seasonal_stats(df: pd.DataFrame):
    try:
        df = df.drop(columns=['gwfg_made', 'gwfg_att', 'gwfg_missed', 'gwfg_blocked', 'gwfg_distance_list'])
        int_cols = ['season', 'completions', 'attempts', 'passing_yards', 'passing_tds', 'passing_interceptions',
                 'sacks_suffered', 'sack_yards_lost', 'sack_fumbles', 'sack_fumbles_lost', 'passing_air_yards',
                 'passing_yards_after_catch', 'passing_first_downs', 'passing_2pt_conversions',
                 'carries', 'rushing_yards', 'rushing_tds', 'rushing_fumbles', 'rushing_fumbles_lost', 'rushing_first_downs',
                 'rushing_2pt_conversions', 'receptions', 'targets', 'receiving_yards', 'receiving_tds',
                 'receiving_fumbles', 'receiving_fumbles_lost', 'receiving_air_yards', 'receiving_yards_after_catch',
                 'receiving_first_downs', 'receiving_2pt_conversions', 'special_teams_tds', 'def_sack_yards', 'timeouts',
                 'passing_10', 'passing_16', 'passing_20', 'passing_40', 'rushing_10', 'rushing_12', 'rushing_20', 'rushing_40',
                 'receiving_10', 'receiving_16', 'receiving_20', 'receiving_40', 'fumbles_forced_by_opp', 'fumbles_not_forced',
                 'fumbles_out_of_bounds', 'fumbles_total', 'fumbles_lost_total', 'pt_att', 'pt_blocked', 'pt_long', 'pt_yards',
                 'pt_inside_20', 'pt_out_of_bounds', 'pt_downed', 'pt_touchback', 'pt_fair_caught', 'pt_returned',
                 'pt_return_yards', 'pt_return_tds', 'pt_net_yards']
        df[int_cols] = df[int_cols].fillna(0).astype(int)

        float_cols = ['passing_epa', 'passing_cpoe', 'rushing_epa', 'receiving_epa','def_sacks', 'fg_pct', 'pat_pct']
        df[float_cols] = df[float_cols].astype(float).round(2)

    except Exception as e:
        logger.error(f'Error altering seasonal team stats dataframe: {e}. File unchanged and script continued. '
              f'Check file team_seasonal_stats.csv pulled from data_fetch.py.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'nfl/team_seasonal_stats.csv', index=False) is None:
            logger.info('Team seasonal stats successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned team seasonal stats data: {e}. File not written and script continued.')
        pass

def main():
    clean_player_ids(pd.read_csv(CSV_DIR / 'nfl/playerids.csv'))
    clean_teams(pd.read_csv(CSV_DIR / 'nfl/team_info.csv'), pd.read_csv(CSV_DIR / 'nfl/AllTeams.csv'))
    clean_players(pd.read_csv(CSV_DIR / 'nfl/player_info.csv'), pd.read_csv(CSV_DIR / 'nfl/AllPlayers.csv'), pd.read_csv(CSV_DIR / 'nfl/playerids.csv'))
    clean_nfl_player_weekly_stats(pd.read_csv(CSV_DIR / 'nfl/player_weekly_stats.csv', low_memory=False))
    clean_nfl_player_season_stats(pd.read_csv(CSV_DIR / 'nfl/player_seasonal_stats.csv', low_memory=False))
    clean_nfl_team_weekly_stats(pd.read_csv(CSV_DIR / 'nfl/team_weekly_stats.csv', low_memory=False))
    clean_nfl_team_seasonal_stats(pd.read_csv(CSV_DIR / 'nfl/team_seasonal_stats.csv', low_memory=False))

if __name__ == '__main__':
    main()