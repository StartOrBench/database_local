import nflreadpy as nfl
import os
from dotenv import load_dotenv
import requests
import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger(__name__)
load_dotenv()
BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / "csv"
API_KEY = os.getenv("API_KEY")
SDIO_LINKS = {
    'AllPlayers': f'https://api.sportsdata.io/v3/nfl/scores/json/PlayersByAvailable?key={API_KEY}',
    'AllTeams': f'https://api.sportsdata.io/v3/nfl/scores/json/AllTeams?key={API_KEY}',
}
headers = {
    "Ocp-Apim-Subscription-Key": API_KEY
}
def write_team_player_info():
    for desc, url in SDIO_LINKS.items():
        r = requests.get(url, headers=headers, timeout=30)
        logger.info(f"{r.status_code}: {desc}")
        r.raise_for_status()

        data = r.json()  # SportsDataIO returns list[dict]

        if not data:
            logger.info(f"No data for {desc}")
            continue

        df = pd.json_normalize(data)

        out_file = CSV_DIR / 'nfl' / f"{desc}.csv"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out_file, index=False)
        logger.info(f"Wrote {len(df)} rows to {out_file}")

# Week + season level player data for 2010 - 2025
def write_player_stats():
    nfl.load_player_stats(seasons = [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], summary_level='reg+post').write_csv(
        CSV_DIR / 'nfl/player_seasonal_stats.csv')
    logger.info("Wrote to csv/nfl/player_seasonal_stats.csv")
    nfl.load_player_stats([2020, 2021, 2022, 2023, 2024, 2025, 2026], summary_level='week').write_csv(
        CSV_DIR / 'nfl/player_weekly_stats.csv')
    logger.info("Wrote to csv/nfl/player_weekly_stats.csv")

# Week + season level team data for 2010 - 2025
def write_team_stats():
    nfl.load_team_stats(seasons = [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], summary_level='reg+post').write_csv(
        CSV_DIR / 'nfl/team_seasonal_stats.csv')
    logger.info("Wrote to csv/nfl/team_seasonal_stats.csv")
    nfl.load_team_stats([2020, 2021, 2022, 2023, 2024, 2025, 2026], summary_level='week').write_csv(
        CSV_DIR / 'nfl/team_weekly_stats.csv')
    logger.info("Wrote to csv/nfl/team_weekly_stats.csv")

# Player IDs
def write_player_ids():
    nfl.load_ff_playerids().write_csv(CSV_DIR / 'nfl/playerids.csv')
    logger.info("Wrote to csv/nfl/playerids.csv")

# Player biographical information
def write_player_info():
    nfl.load_players().write_csv(CSV_DIR / 'nfl/player_info.csv')
    logger.info("Wrote to csv/nfl/player_info.csv")

# Team information
def write_team_info():
    nfl.load_teams().write_csv(CSV_DIR / 'nfl/team_info.csv')
    logger.info("Wrote to csv/nfl/team_info.csv")

# Most recent week's rosters
def write_team_rosters():
    nfl.load_rosters().write_csv(CSV_DIR / 'nfl/rosters.csv')
    logger.info("Wrote to csv/nfl/rosters.csv")

def main():
    write_team_player_info()
    write_player_stats()
    write_team_stats()
    write_player_ids()
    write_player_info()
    write_team_info()
    write_team_rosters()

if __name__ == '__main__':
    main()