import os
from pathlib import Path
import pandas as pd
import ast

# TODO:
# documentation

# ------
# CONFIG
# ------
BASE_DIR = Path(__file__).resolve().parent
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

    except Exception as e:
        print(f'Error altering player ids dataframe: {e}. File unchanged and script continued. '
              f'Check file playerids.csv pulled from data_fetch.py')
        pass

    try:
        if df.to_csv(CSV_DIR / 'playerids.csv', index=False) is None:
            print('Player ids successfully cleaned and saved.')
    except Exception as e:
        print(f'Error saving cleaned player ids data: {e}. File not written and script continued.')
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
                               'SecondaryColor':'color2', 'TertiaryColor':'color3','QuaternaryColor':'color4'})
              .fillna({'head_coach': '', 'off_coord': '', 'def_coord': '', 'st_coord': '', 'color3': '', 'color4': ''}))
        df_nflpy = df_nflpy[['team_abbr', 'team_logo_espn', 'team_wordmark']]
        df = ((df_sdio.merge(df_nflpy, left_on='team_key', right_on='team_abbr')
              .drop(['team_abbr', 'team_id'], axis=1))
              .rename(columns={'team_logo_espn':'logo_url', 'team_workmark':'workmark_url'}))

    except Exception as e:
        print(f'Error altering nfl_teams dataframe: {e}. File unchanged and script continued.'
              f'Check if AllTeams.csv has been recently pulled from SportsDataIO via fetch_and_save.py')
        pass

    try:
        if df.to_csv(CSV_DIR / 'AllTeams.csv', index=False) is None:
            print('NFL Teams successfully cleaned and saved.')
    except Exception as e:
        print(f'Error saving cleaned teams data: {e}. File not written and script continued.')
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

        df_nflpy = df_nflpy[['gsis_id', 'headshot', 'college_name', 'draft_year', 'draft_round', 'draft_pick', 'draft_team']]
        df_nflpy['college_name'] = df_nflpy['college_name'].str.split(';').str[0].str.strip()
        int_cols = ['draft_year', 'draft_round', 'draft_pick']
        df_nflpy[int_cols] = df_nflpy[int_cols].astype('Int64')

        df = (df_sdio.merge(df_ids[['gsis_id', 'fantasy_data_id']], left_on='sportsdataio_id', right_on='fantasy_data_id')
              .merge(df_nflpy, on='gsis_id')
              .drop(['gsis_id', 'fantasy_data_id'], axis=1))

    except Exception as e:
        print(f'Error altering nfl_players dataframe: {e}. File unchanged and script continued. '
              f'Check if AllPlayers.csv has been recently pulled from SportsDataIO via fetch_and_save.py')
        pass

    try:
        if df.to_csv(CSV_DIR / 'AllPlayers.csv', index=False) is None:
            print('NFL Players successfully cleaned and saved.')
    except Exception as e:
        print(f'Error saving cleaned players data: {e}. File not written and script continued.')
        pass

#Load files to be cleaned
def load_files():
    return {
        'nfl_teams': pd.read_csv(CSV_DIR / 'AllTeams.csv'),
        'nfl_players': pd.read_csv(CSV_DIR / 'AllPlayers.csv'),
        'sleeper_players': pd.read_csv(CSV_DIR / 'sleeper_players.csv'),
        'sleeper_user_leagues': pd.read_json(JSON_DIR / 'user_leagues_response.json'),

        #hard coded. For future dev, get all leagues for a user and loop through them to get rosters,
        # then clean and save each. For now just one league to test.
        'sleeper_league_team_info': pd.read_json(JSON_DIR / 'league_1180943907843325952_team_info.json'),
        'sleeper_league_data': pd.read_json(JSON_DIR / 'league_1180943907843325952_rosters_response.json'),
        'nfl_weekly_stats': pd.read_csv(CSV_DIR / 'player_weekly_stats_21_24.csv'),
        'nfl_player_ids': pd.read_csv(CSV_DIR / 'nfl_player_ids.csv'),
        'nfl_season_stats': pd.read_csv(CSV_DIR / 'player_season_stats_15_24.csv'),
    }

def clean_sleeper_user_league(df: pd.DataFrame) -> None:
    try:
        df = df[['league_id', 'season', 'name', 'roster_positions', 'total_rosters', 'scoring_settings', 'draft_id']]
        df['roster_positions'] = df['roster_positions'].apply(lambda x: len(x) if x is not None else 0)
        df['scoring_settings'] = 1 #eventually this reads the settings but for now...
        df = df.rename(columns={'name':'league_name', 'roster_positions':'roster_size', 'total_rosters':'num_teams',
                                'scoring_settings':'league_rules'})
        df['current_week'] = 14

    except Exception as e:
        print(f'Error altering sleeper_user_leagues dataframe: {e}. File unchanged and script continued. '
              f'Check file user_leagues_response.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'SleeperUserLeagues.csv', index=False) is None:
            print('Sleeper user leagues successfully cleaned and saved.')
    except Exception as e:
        print(f'Error saving cleaned sleeper user leagues data: {e}. File not written and script continued.')
        pass

def clean_sleeper_league(df: pd.DataFrame, df2: pd.DataFrame) -> None:
    try:
        metadata = (df[['owner_id','settings']].rename(columns={'owner_id':'user_id'})).set_index('user_id')
        metadata = metadata['settings'].apply(pd.Series)
        metadata = metadata[['fpts', 'wins', 'losses']]
        names = df2[['user_id', 'display_name', 'metadata']].set_index(['user_id', 'display_name'])
        names = names['metadata'].apply(pd.Series)
        names = names[['team_name']]
        metadata = pd.merge(metadata, names, left_index=True, right_index=True, how='left')

        df = df[['league_id', 'owner_id', 'players', 'starters']]
        df = df.explode('players').rename(columns={'players':'player_id'})
        df['is_starter'] = df.apply(
            lambda row: row['player_id'] in row['starters'], axis=1
        )
        df = df.drop(columns=['starters']).reset_index(drop=True)

    except Exception as e:
        print(f'Error altering sleeper_league_data dataframe: {e}. File unchanged and script continued. '
              f'Check file league_[league_id].')
        pass

    try:
        if df.to_csv(CSV_DIR / ('SleeperLeague' + str(df['league_id'][0]) + 'Rosters.csv'), index=False) is None:
            print('Sleeper league rosters successfully cleaned and saved.')

            if metadata.to_csv(CSV_DIR / ('SleeperLeague' + str(df['league_id'][0]) + 'TeamInfo.csv'), index=True) is None:
                print('Sleeper league team info successfully cleaned and saved.')
    except Exception as e:
        print(f'Error saving cleaned sleeper league data: {e}. File not written and script continued.')
        pass

def clean_nfl_weekly_stats(df: pd.DataFrame) -> None:
    try:
        df = df.drop(columns=['player_name', 'position', 'position_group'])
        df = df.rename(columns={'recent_team': 'team', 'opponent_team':'opponent'})
        int_cols = ['season', 'week', 'completions', 'attempts', 'passing_yards', 'passing_tds', 'interceptions',
                 'sacks', 'sack_yards', 'sack_fumbles', 'sack_fumbles_lost', 'passing_air_yards',
                 'passing_yards_after_catch', 'passing_first_downs', 'passing_2pt_conversions',
                 'carries', 'rushing_yards', 'rushing_tds', 'rushing_fumbles', 'rushing_fumbles_lost', 'rushing_first_downs',
                 'rushing_2pt_conversions', 'receptions', 'targets', 'receiving_yards', 'receiving_tds',
                 'receiving_fumbles', 'receiving_fumbles_lost', 'receiving_air_yards', 'receiving_yards_after_catch',
                 'receiving_first_downs', 'receiving_2pt_conversions', 'special_teams_tds']
        df[int_cols] = df[int_cols].astype(int)

        float_cols = ['passing_epa', 'pacr', 'dakota', 'rushing_epa', 'receiving_epa', 'racr', 'target_share',
                 'air_yards_share', 'wopr', 'fantasy_points_ppr']
        df[float_cols] = df[float_cols].astype(float).round(2)

    except Exception as e:
        print(f'Error altering weekly stats dataframe: {e}. File unchanged and script continued. '
              f'Check file player_weekly_stats_21_24.csv pulled from nfl_py_fetch.py.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'player_weekly_stats_21_24.csv', index=False) is None:
            print('Player weekly stats successfully cleaned and saved.')
    except Exception as e:
        print(f'Error saving cleaned player weekly stats data: {e}. File not written and script continued.')
        pass

def clean_nfl_season_stats(df: pd.DataFrame) -> None:
    try:
        int_cols = ['passing_yards', 'interceptions', 'sacks', 'sack_yards', 'passing_air_yards', 'passing_yards_after_catch',
                    'passing_first_downs', 'rushing_yards', 'rushing_fumbles', 'rushing_fumbles_lost', 'rushing_first_downs',
                    'receiving_yards', 'receiving_fumbles', 'receiving_air_yards', 'receiving_yards_after_catch', 'receiving_first_downs',
                    'special_teams_tds', 'receiving_fumbles_lost']
        df[int_cols] = df[int_cols].astype(int)

        float_cols = ['passing_epa', 'pacr', 'dakota', 'rushing_epa', 'receiving_epa', 'racr',
                      'wopr', 'fantasy_points', 'fantasy_points_ppr', 'target_share', 'air_yards_share', 'yac_share',
                      'receiving_yards_share', 'receiving_first_down_share', 'dom', 'fantasy_ppr_share']
        df[float_cols] = df[float_cols].astype(float).round(2)

    except Exception as e:
        print(f'Error altering season stats dataframe: {e}. File unchanged and script continued. '
              f'Check file player_season_stats_15_24.csv pulled from nfl_py_fetch.py.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'player_season_stats_15_24.csv', index=False) is None:
            print('Player season stats successfully cleaned and saved.')
    except Exception as e:
        print(f'Error saving cleaned player season stats data: {e}. File not written and script continued.')
        pass


def main():
    #dataframes = load_files()
    clean_player_ids(pd.read_csv(CSV_DIR / 'playerids.csv'))
    clean_teams(pd.read_csv(CSV_DIR / 'team_info.csv'), pd.read_csv(CSV_DIR / 'AllTeams.csv'))
    clean_players(pd.read_csv(CSV_DIR / 'player_info.csv'), pd.read_csv(CSV_DIR / 'AllPlayers.csv'), pd.read_csv(CSV_DIR / 'playerids.csv'))
    # clean_sleeper_user_league(dataframes['sleeper_user_leagues'])
    # clean_sleeper_league(dataframes['sleeper_league_data'], dataframes['sleeper_league_team_info'])
    # clean_nfl_weekly_stats(dataframes['nfl_weekly_stats'])
    # clean_nfl_season_stats(dataframes['nfl_season_stats'])

if __name__ == '__main__':
    main()