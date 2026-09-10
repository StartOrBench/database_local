import requests
from pathlib import Path
import pandas as pd
import logging

logger = logging.getLogger(__name__)


BASE_DIR = Path(__file__).resolve().parent.parent
JSON_DIR = BASE_DIR / "json/scoring"
CSV_DIR = BASE_DIR / "csv/nfl"
SCOREBOARD = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard'
def fetch_week(season, week):
        params = {'dates': season, 'seasontype': 2, 'week': week}
        response = requests.get(SCOREBOARD, params=params, timeout=30)
        response.raise_for_status()
        return response.json()['events']

def clean_week(response):
    games = []
    for event in response:
        games.append({
            'game_id': event['id'],
            'season': event['season']['year'],
            'week': event['week']['number'],
            'game_datetime': event['date'],
            'game_state': event['status']['type']['state'], #pre, in, post
            'game_status': event['status']['type']['name'], #STATUS_SCHEDULED, STATUS_IN_PROGRESS, STATUS_HALFTIME, STATUS_END_PERIOD, STATUS_FINAL, STATUS_FINAL, plus disruption cases like STATUS_POSTPONED, STATUS_CANCELED, STATUS_DELAYED, STATUS_SUSPENDED
            'period': event['status']['period'], #0 pre, 1-4 quarters, 5 overtime
            'gameclock': event['status']['displayClock'],
            'home_team': event['competitions'][0]['competitors'][0]['team']['abbreviation'],
            'home_score': event['competitions'][0]['competitors'][0]['score'],
            'away_team': event['competitions'][0]['competitors'][1]['team']['abbreviation'],
            'away_score': event['competitions'][0]['competitors'][1]['score'],
        })

    return games

def fetch_remaining_weeks(cur_week):
    season = []
    for i in range(cur_week, 19):
        season.extend(clean_week(fetch_week(2026, i)))
    pd.DataFrame(season).to_csv(CSV_DIR / "season_schedule.csv", index=False)
    logger.info(f"Wrote {len(season)} rows to csv/nfl/season_schedule.csv")
def main():
    fetch_remaining_weeks(1)

if __name__ == "__main__":
    main()
