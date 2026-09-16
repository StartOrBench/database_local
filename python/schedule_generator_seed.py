import json
from pathlib import Path
import pandas as pd
import logging
import psycopg
from db import connect

logger = logging.getLogger(__name__)
JSON_DIR = Path(__file__).parent.parent / 'json/league_schedules'
CSV_DIR = Path(__file__).parent.parent / 'csv/leagues'

# Source - https://stackoverflow.com/a/72656191
# Posted by Arcyno, modified by community. See post 'Timeline' for change history
# Retrieved 2026-09-09, License - CC BY-SA 4.0
def makePairing(league_id, num_teams):
    """
    Given a number o teams, returns a JSON file with a schedule for 18 weeks of matchups.
    :param num_teams:
    :return: .JSON file
    """
    inputList = list(range(1, num_teams + 1))
    if len(inputList) % 2 == 1:
        inputList.append("Bye Week")

    schedule: dict[str, list[tuple[int, int]]] = {}

    for round in range(1, 19, 1):
        round_pairings = list()
        first_half = inputList[:int(len(inputList) / 2)]
        second_half = list(reversed(inputList[int(len(inputList) / 2):]))

        for element in range(len(first_half)):
            round_pairings.append((first_half[element], second_half[element]))

        schedule[round] = round_pairings
        inputList = inputList[0:1] + inputList[2:] + inputList[1:2]

    return json.dump(schedule, open(JSON_DIR / f'league{league_id}_schedule.json', 'w'))

def convert_schedule(league_id, season):
    weeks = []
    for week in range(1, 19, 1):
        weeks.append({
            'league_id': league_id,
            'season': season,
            'week': week,
        })
    pd.DataFrame(weeks, columns=['league_id', 'season', 'week']).to_csv(CSV_DIR / f'league{league_id}_{season}_schedule.csv', index=False)

    conn = connect()
    cur = conn.cursor()
    try:
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='fantasy_league_schedule')")
        if not cur.fetchone()[0]:
            raise Exception('Table "fantasy_league_schedule" does not exist. Run schema files first.')

        query = '''
            copy fantasy_league_schedule (
            league_id, season, week
            ) from stdin with csv header
        '''

        with open(CSV_DIR / f'league{league_id}_{season}_schedule.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        logger.info(f'League {league_id} season {season} schedule framework seeded.')
        conn.commit()
    except Exception as e:
        logger.error(e)

    matchups = pd.read_json(JSON_DIR / f'league{league_id}_schedule.json').transpose()
    matchups.index.name = 'week'

    cur.execute('select schedule_id, week from fantasy_league_schedule where league_id = (%s)', (league_id,))
    ids = pd.DataFrame(cur.fetchall(), columns=['schedule_id', 'week'])
    matchups = pd.merge(ids, matchups, left_on='week', right_on='week', how='inner').drop('week', axis=1).set_index('schedule_id')
    matchups = (
        matchups.stack()
        .reset_index(level=1, drop=True)
        .apply(pd.Series)
        .set_axis(['home', 'away'], axis=1)
        .reset_index()
    )

    # schedule uses team numbers 1..N; give each team a fixed number, then swap in user_team_id
    cur.execute('''
        select row_number() over (order by provider_team_id nulls last, created_at, user_team_id), user_team_id
        from fantasy_team_info
        where league_id = (%s)
    ''', (league_id,))
    slot_to_team = dict(cur.fetchall())
    matchups[['home', 'away']] = matchups[['home', 'away']].apply(lambda col: col.map(slot_to_team))

    matchups.to_csv(CSV_DIR / f'league{league_id}_{season}_matchups.csv', index=False)
    try:
        cur.execute("SELECT EXISTS(SELECT FROM information_schema.tables WHERE table_name='schedule_matchups')")
        if not cur.fetchone()[0]:
            raise Exception('Table "schedule_matchups" does not exist. Run schema files first.')

        query = '''
            copy schedule_matchups (
            schedule_id, home, away
            ) from stdin with csv header
        '''

        with open(CSV_DIR / f'league{league_id}_{season}_matchups.csv') as f:
            with cur.copy(query) as copy:
                copy.write(f.read())

        logger.info(f'League {league_id} season {season} matchups seeded.')
        conn.commit()
    except Exception as e:
        logger.error(e)
