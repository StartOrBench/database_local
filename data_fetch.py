import nflreadpy as nfl

# Week + season level player data for 2010 - 2025
def write_player_stats():
    nfl.load_player_stats(seasons = [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025], summary_level='reg+post').write_csv('csv/player_seasonal_stats.csv')
    nfl.load_player_stats([2020, 2021, 2022, 2023, 2024, 2025], summary_level='week').write_csv('csv/player_weekly_stats.csv')

# Week + season level team data for 2010 - 2025
def write_team_stats():
    nfl.load_team_stats(seasons = [2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025], summary_level='reg+post').write_csv('csv/team_seasonal_stats.csv')
    nfl.load_team_stats([2020, 2021, 2022, 2023, 2024, 2025], summary_level='week').write_csv('csv/team_weekly_stats.csv')

# Player IDs
def write_player_ids():
    nfl.load_ff_playerids().write_csv('csv/playerids.csv')

# Player biographical information
def write_player_info():
    nfl.load_players().write_csv('csv/player_info.csv')

# Team information
def write_team_info():
    nfl.load_teams().write_csv('csv/team_info.csv')

# Most recent week's rosters
def write_team_rosters():
    nfl.load_rosters().write_csv('csv/rosters.csv')
def main():
    write_player_stats()
    write_team_stats()
    write_player_ids()
    write_player_info()
    write_team_info()
    write_team_rosters()

if __name__ == '__main__':
    main()