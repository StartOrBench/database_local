import os
from pathlib import Path
import pandas as pd

# TODO:
# documentation

# ------
# CONFIG
# ------
BASE_DIR = Path(__file__).resolve().parent
CSV_DIR = BASE_DIR / "csv"

# ------
# IMPLEMENTATION
# ------

#Load files to be cleaned
def load_files():
    return {
        "nfl_teams": pd.read_csv(CSV_DIR / "AllTeams.csv"),
        "nfl_players": pd.read_csv(CSV_DIR / "AllPlayers.csv"),
        "sleeper_players": pd.read_csv(CSV_DIR / "sleeper_players.csv"),
    }

'''
Clean teams data and replace CSV with cleaned version. Selects columns, renames to match DB, fills nulls.
Values with null are replaced with an empty string to ease handling in frontend - some coaches and colors are null.

Assumes fetch_and_save_py has recently pulled from SportsDataIO and saved to CSV.
:param df: DataFrame containing raw teams data loaded from CSV
'''
def clean_teams(df: pd.DataFrame) -> None:
    try:
        df = (df[["Key","TeamID","City","Name","FullName","Conference","Division","ByeWeek",
                  "HeadCoach","OffensiveCoordinator","DefensiveCoordinator","SpecialTeamsCoach",
                  "OffensiveScheme","DefensiveScheme","PrimaryColor","SecondaryColor","TertiaryColor",
                  "QuaternaryColor","WikipediaLogoUrl"]]
              .rename(columns={"Key":"team_key","TeamID":"team_id","City":"city","Name":"nickname",
                               "FullName":"full_name", "Conference":"conference","Division":"division",
                               "ByeWeek":"bye_week", "HeadCoach":"head_coach","OffensiveCoordinator":"off_coord",
                               "DefensiveCoordinator":"def_coord","SpecialTeamsCoach":"st_coord",
                               "OffensiveScheme":"off_scheme","DefensiveScheme":"def_scheme", "PrimaryColor":"color1",
                               "SecondaryColor":"color2", "TertiaryColor":"color3","QuaternaryColor":"color4",
                               "WikipediaLogoUrl":"logo_url"})
              .fillna({"head_coach": "", "off_coord": "", "def_coord": "", "st_coord": "", "color3": "", "color4": ""}))

    except Exception as e:
        print(f"Error altering nfl_teams dataframe: {e}. File unchanged and script continued. "
              f"Check if AllTeams.csv has been recently pulled from SportsDataIO via fetch_and_save.py")
        pass

    try:
        if df.to_csv(CSV_DIR / "AllTeams.csv", index=False) is None:
            print("NFL Teams successfully cleaned and saved.")
    except Exception as e:
        print(f"Error saving cleaned teams data: {e}. File not written and script continued.")
        pass

def player_id_link(df: pd.DataFrame) -> None:
    # Access dataframes like: dataframes["nfl_teams"], etc.
    pass

def main():
    dataframes = load_files()
    clean_teams(dataframes["nfl_teams"])
    player_id_link(dataframes["nfl_players"])

if __name__ == "__main__":
    main()