import httpx
import json
import pandas as pd

'''
Sleeper_league_grab.py
Author: Alex Zang
Date: Feb. 5, 2026

Simulates a user entering his information and gathering all rosters
in the leagues the participate in for the given year.

Only supports Sleeper platform.

Input:
zang173
2025 (multi league) OR 2026 (single league)

TODO:
- Handle exceptions properly
'''

base_url = "https://api.sleeper.app/v1"
user_url = "/user/<username>"
league_url = "/user/<user_id>/leagues/nfl/<season>"
league_rosters_url = "/league/<league_id>/rosters"
user_team_url = "/league/<league_id>/users"

def get_sleeper_players():
    url = "https://api.sleeper.app/v1/players/nfl"
    with httpx.Client() as client:
        try:
            response = client.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()

        except Exception as e:
            print(e)

    sleeper_players = pd.DataFrame.from_dict(data, orient="index").reset_index().rename(columns={"index": "player_id"})
    sleeper_players.to_csv('sleeper_players.csv', index=False)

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
            with open('../json/user_leagues_response.json', 'w') as write_file:
                json.dump(user_leagues_json, write_file)

            leagues = [
                {
                    'league_name': item['name'],
                    'league_id': item['league_id'],

                } for item in user_leagues_json
            ]

            #Call to get rosters within league
            get_user_roster(leagues, client)

        except Exception as e:
            print(e)

#Gets rosters of all teams in league
def get_user_roster(leagues, client):
    try:
        for league in leagues:
            league_id = league['league_id']
            rosters_response = client.get(base_url + league_rosters_url.replace('<league_id>', league_id),
                                          timeout=10)
            rosters_response.raise_for_status()
            league_rosters_response = rosters_response.json()

            #Writes JSON for what Sleeper returns when grabbing rosters from a specific league. Players on roster,
            #record, points scored, etc.
            with open('league_' + league_id + '_rosters_response.json', 'w') as write_file:
                json.dump(league_rosters_response, write_file)

            team_info_response = client.get(base_url + user_team_url.replace('<league_id>', league_id),
                                          timeout=10)
            team_info_response.raise_for_status()
            team_info = team_info_response.json()

            with open('league_' + league_id + '_team_info.json', 'w') as write_file:
                json.dump(team_info, write_file)

            #Call to merge tables
            pair_players(league_rosters_response)

    except Exception as e:
        print(e)

#Prints players on a roster from a team. Current just hardcoded to pick first roster.
#Can loop through to get all teams if wanted.
def pair_players(rosters_response):
    roster = rosters_response[0]['players'] #just picks arbitrary first team listed
    roster = pd.DataFrame(roster, columns=['player_id'])
    sleeper_ids = pd.read_csv('sleeper_players.csv')
    roster_with_names = pd.merge(roster, sleeper_ids, left_on='player_id', right_on='player_id')
    print(roster_with_names[['full_name','player_id']])

def main():
    # uncomment to pull sleeper roster - not necessary until their DB is updated w/ roster updates
    # get_sleeper_players()

    username = input("Username: \n")
    season = input("Season: \n")

    get_user_leagues(username, season)

if __name__ == '__main__':
    main()