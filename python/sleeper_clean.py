import pandas as pd
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / 'csv'
JSON_DIR = BASE_DIR / 'json'
def as_jsonb(value) -> str:
    """league_rules is jsonb not null, so a missing payload has to be '{}', not ''."""
    if value is None or not isinstance(value, (dict, list)):
        return '{}'
    return json.dumps(value)


def join_policy_of(settings) -> str:
    settings = settings if isinstance(settings, dict) else {}
    return 'COMMISSIONER_INVITE' if settings.get('commissioner_direct_invite') else 'OPEN'


def clean_sleeper_user_league(df: pd.DataFrame) -> None:
    try:
        # visibility/join_policy/league_rules are not-null in fantasy_leagues, and
        # the source columns for them are dropped by the projection below.
        raw = df
        df = df[['league_id', 'season', 'name', 'roster_positions', 'total_rosters', 'draft_id']]
        df['roster_positions'] = df['roster_positions'].apply(lambda x: len(x) if x is not None else 0)
        df = df.rename(columns={'league_id':'external_id', 'name':'league_name', 'roster_positions':'roster_size', 'total_rosters':'num_teams',
                                'scoring_settings':'scoring_preset'})
        df.insert(1, 'provider', 'sleeper')
        df.insert(2, 'commissioner_id', pd.NA)
        df.insert(5, 'visibility', 'PRIVATE')
        df.insert(6, 'join_policy', 'COMMISSIONER_INVITE')
        df.insert(9, 'current_week', 1) #TODO: set active week
        df.insert(10, 'league_rules', '{}')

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
        df = df.rename(columns={'owner_id':'provider_user_id', 'league_id':'external_id', 'roster_id': 'provider_team_id'})
        df = df.explode('players').rename(columns={'players':'player_id'})
        df['is_starter'] = df.apply(
            lambda row: row['player_id'] in row['starters'], axis=1
        )
        df = df.drop(columns=['starters']).reset_index(drop=True)

    except Exception as e:
        logger.error(f'Error altering sleeper_league_data dataframe: {e}. File unchanged and script continued.')
        pass

    try:
        if df.to_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(df['external_id'][0]) + 'Rosters.csv'), index=False) is None:
            logger.info('Sleeper league rosters successfully cleaned and saved.')

            if metadata.to_csv(CSV_DIR / ('sleeper/SleeperLeague' + str(df['external_id'][0]) + 'TeamInfo.csv'), index=True) is None:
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