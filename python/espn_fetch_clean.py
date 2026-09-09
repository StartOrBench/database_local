from espn_api.football import League
from espn_api.football.constant import PRO_TEAM_MAP
import json
import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / 'csv'

# espn abbreviations that disagree with nfl_team_info.team_key
ESPN_TEAM_KEY_OVERRIDES = {'WSH': 'WAS'}

def clean_espn_league(leagueid, swid, espn_s2, year=2026) -> None:
    try:
        fleague = League(league_id=leagueid,
                         year=year,
                         swid=swid,
                         espn_s2=espn_s2,
                         fetch_league=True)

        leagueinfo_df = pd.DataFrame([{
            'external_id': leagueid,
            'provider': 'espn',
            'commissioner_id': pd.NA,
            'season': year,
            'league_name': fleague.settings.name,
            # Reached with swid/espn_s2 cookies, so the league is private by definition.
            'visibility': 'PRIVATE',
            'join_policy': 'COMMISSIONER_INVITE',
            'roster_size': sum(fleague.settings.position_slot_counts.values()),
            'num_teams': len(fleague.teams),
            'current_week': fleague.current_week,
            'league_rules': json.dumps(getattr(fleague.settings, 'scoring_format', None) or {}),
            'draft_id': 0,
        }])

        teams = []
        for team in fleague.teams:
            owners = team.owners or []
            teams.append({
                'external_id': leagueid,
                'provider_team_id': team.team_id,
                'provider_user_id': str(owners[0].get('id')).strip('{}').upper(),
                'tot_points': team.points_for,
                'wins': team.wins,
                'losses': team.losses,
                'team_name': team.team_name,
                'owner_name': owners[0].get('displayName')
            })

        teaminfo_df = pd.DataFrame(teams, columns=['external_id', 'provider_team_id', 'provider_user_id', 'tot_points', 'wins', 'losses',
                                                   'team_name', 'owner_name'])
        rosters = []
        for team in fleague.teams:
            team_id = team.team_id
            for player in team.roster:
                rosters.append({'provider_team_id': team_id, 'player_id': espn_player_key(player),
                                'is_starter': player.lineupSlot not in ('BE', 'IR')})
        roster_df = pd.DataFrame(rosters, columns=['provider_team_id', 'player_id', 'is_starter'])

    except Exception as e:
        logger.error(f'Error building espn_league dataframe: {e}. File unchanged and script continued. '
              f'Check league id {leagueid} and credentials.')
        return

    try:
        if leagueinfo_df.to_csv(CSV_DIR / f'espn/league{leagueid}LeagueInfo.csv', index=False) is None:
            logger.info('ESPN league info successfully cleaned and saved.')

        if teaminfo_df.to_csv(CSV_DIR / f'espn/league{leagueid}TeamInfo.csv', index=False) is None:
            logger.info('ESPN team info successfully cleaned and saved.')

        if roster_df.to_csv(CSV_DIR / f'espn/league{leagueid}RosterInfo.csv', index=False) is None:
            logger.info('ESPN roster info successfully cleaned and saved.')

    except Exception as e:
        logger.error(f'Error saving cleaned espn league data: {e}. File not written and script continued.')

def espn_player_key(player):
    # espn gives d/st a negative synthetic id, so write the team abbreviation into player_id instead.
    # this matches the sleeper roster csv, letting the seeder split players from defenses the same way.
    if player.playerId < 0:
        abbr = PRO_TEAM_MAP.get(-player.playerId - 16000)
        return ESPN_TEAM_KEY_OVERRIDES.get(abbr, abbr)
    return player.playerId

def same_swid(member_id, swid) -> bool:
    return str(member_id).strip('{}').upper() == str(swid).strip('{}').upper()

def main():
    clean_espn_league(886531664,
                      '9F8BC138-E98F-4126-8BC1-38E98FC126DF',
                      'AEByOctmyvasq1JkZBSJjBCSvDfJZmyDaE0GiqnF3WyLdomFkUfPH7xhaW5oTlrUa5EKdYvXE4C5%2FY7S9KHrjyzM3pPJmICz1tmLXOwm7bR90NqNrW2VhF3Fpmp24KFzY3v5IXJS3n2CIgHXYvp2iIGDNev8q2YXRbi1FkJsS%2Bp9rU3YqjMS%2Bxpw8wmPbEwJpvIOGJUAABKetVPuTR3jmErIhw%2Fbg8zw4No46sIcsAixktokcECqWaeuef2mh%2BDO%2BC9fbHXScH3R0etLX%2F8I4LSK',
                      2026
                      )

if __name__ == "__main__":
    main()