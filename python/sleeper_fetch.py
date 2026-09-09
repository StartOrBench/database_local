import httpx
import json
import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# Anchored to the file, not the cwd: main.py runs from the repo root and these
# scripts run from python/, and a relative path can only be right for one.
BASE_DIR = Path(__file__).resolve().parent.parent
JSON_DIR = BASE_DIR / 'json'

base_url = "https://api.sleeper.app/v1"
user_url = "/user/<username>"
league_url = "/user/<user_id>/leagues/nfl/<season>"
league_rosters_url = "/league/<league_id>/rosters"
user_team_url = "/league/<league_id>/users"

#Gets the leagues a player is in and makes a call to get_user_roster
def get_user_leagues(username, season):
    with httpx.Client() as client:
        try:
            user_response = client.get(base_url + user_url.replace('<username>', username),
                                  timeout=10)
            user_response.raise_for_status()
            user_id = user_response.json()['user_id']

            league_response = client.get(base_url + league_url.replace('<user_id>', user_id).replace('<season>', season),
                                  timeout=10)
            league_response.raise_for_status()
            user_leagues_json = league_response.json()

            # Writes to file what Sleeper returns when getting the leagues they were affiliated with that year. Include
            # information that could be useful like league name, draft id, league scoring settings, etc.
            with open(JSON_DIR / 'sleeper/user_leagues_response.json', 'w') as write_file:
                json.dump(user_leagues_json, write_file)

            leagues = [
                {
                    'league_name': item['name'],
                    'league_id': item['league_id'],

                } for item in user_leagues_json
            ]

            #Call to get rosters within league
            get_rosters(leagues, client)

        except Exception as e:
            logger.error(e)
            raise

#Gets rosters of all teams in league
def get_rosters(leagues, client):
    try:
        for league in leagues:
            league_id = league['league_id']
            rosters_response = client.get(base_url + league_rosters_url.replace('<league_id>', league_id),
                                          timeout=10)
            rosters_response.raise_for_status()
            league_rosters_response = rosters_response.json()

            #Writes JSON for what Sleeper returns when grabbing rosters from a specific league. Players on roster,
            #record, points scored, etc.
            with open(JSON_DIR / ('sleeper/league_' + league_id + '_rosters_response.json'), 'w') as write_file:
                json.dump(league_rosters_response, write_file)

            team_info_response = client.get(base_url + user_team_url.replace('<league_id>', league_id),
                                          timeout=10)
            team_info_response.raise_for_status()
            team_info = team_info_response.json()

            with open(JSON_DIR / ('sleeper/league_' + league_id + '_team_info.json'), 'w') as write_file:
                json.dump(team_info, write_file)

    except Exception as e:
        logger.error(e)

def main():
    username = input("Username: \n")
    season = input("Season: \n")

    get_user_leagues(username, season)

if __name__ == '__main__':
    main()