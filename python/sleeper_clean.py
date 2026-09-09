import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / 'csv'
JSON_DIR = BASE_DIR / 'json'
def clean_sleeper_user_league(df: pd.DataFrame) -> None:
    try:
        df = df[['league_id', 'season', 'name', 'roster_positions', 'total_rosters','scoring_settings', 'draft_id']]
        df['roster_positions'] = df['roster_positions'].apply(lambda x: len(x) if x is not None else 0)
        df['scoring_settings'] = pd.NA
        df = df.rename(columns={'league_id':'provider_league_id', 'name':'league_name', 'roster_positions':'roster_size', 'total_rosters':'num_teams',
                                'scoring_settings':'scoring_preset'})
        df.insert(0, 'provider', 'sleeper')
        df.insert(6, 'join_policy', pd.NA)
        df.insert(7, 'visibility', pd.NA)
        df.insert(8, 'commissioner_team_name', pd.NA)
        df.insert(9, 'current_week', 0)
        df.insert(10, 'roster_preset', pd.NA)

    except Exception as e:
        logger.error(f'Error altering sleeper_user_leagues dataframe: {e}. File unchanged and script continued. '
              f'Check file user_leagues_response.')
        pass

    try:
        if df.to_csv(CSV_DIR / 'sleeper/SleeperUserLeagues.csv', index=False) is None:
            logger.info('Sleeper user leagues successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned sleeper user leagues data: {e}. File not written and script continued.')
        pass

def clean_sleeper_league(df: pd.DataFrame, df2: pd.DataFrame) -> None:
    try:
        metadata = ((df[['owner_id', 'roster_id', 'settings']].rename(columns={'owner_id':'provider_user_id', 'roster_id': 'provider_team_id'}))
                    .set_index(['provider_user_id', 'provider_team_id']))
        metadata = metadata['settings'].apply(pd.Series)
        metadata = metadata[['fpts', 'wins', 'losses']]



        names = df2[['user_id', 'display_name', 'metadata']].rename(columns={'user_id':'provider_user_id'}).set_index(['provider_user_id', 'display_name'])
        names = names['metadata'].apply(pd.Series)
        names = names[['team_name']].reset_index(drop=False)
        names['team_name'] = names['team_name'].fillna("Team " + names['display_name'])
        names = names.set_index(['provider_user_id', 'display_name'])

        metadata = pd.merge(metadata, names, left_index=True, right_index=True, how='left')

        df = df[['league_id', 'roster_id', 'owner_id', 'players', 'starters']]
        df = df.rename(columns={'owner_id':'provider_user_id', 'league_id':'provider_league_id', 'roster_id': 'provider_team_id'})
        df = df.explode('players').rename(columns={'players':'player_id'})
        df['is_starter'] = df.apply(
            lambda row: row['player_id'] in row['starters'], axis=1
        )
        df = df.drop(columns=['starters']).reset_index(drop=True)

    except Exception as e:
        logger.error(f'Error altering sleeper_league_data dataframe: {e}. File unchanged and script continued.')
        pass

    try:
        if df.to_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(df['provider_league_id'][0]) + 'Rosters.csv'), index=False) is None:
            logger.info('Sleeper league rosters successfully cleaned and saved.')

            if metadata.to_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(df['provider_league_id'][0]) + 'TeamInfo.csv'), index=True) is None:
                logger.info('Sleeper league team info successfully cleaned and saved.')
    except Exception as e:
        logger.error(f'Error saving cleaned sleeper league data: {e}. File not written and script continued.')
        pass

def main():
    clean_sleeper_user_league(pd.read_json(JSON_DIR / 'sleeper/user_leagues_response.json'))
    clean_sleeper_league(pd.read_json(JSON_DIR / 'sleeper/league_1319076337654202368_rosters_response.json')
                         ,pd.read_json(JSON_DIR / 'sleeper/league_1319076337654202368_team_info.json'))
    clean_sleeper_league(pd.read_json(JSON_DIR / 'sleeper/league_1389319512200847360_rosters_response.json')
                         , pd.read_json(JSON_DIR / 'sleeper/league_1389319512200847360_team_info.json'))


if __name__ == '__main__':
    main()