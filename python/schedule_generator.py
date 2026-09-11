import json
from pathlib import Path
JSON_DIR = Path(__file__).parent.parent / 'json/league_schedules'

# Source - https://stackoverflow.com/a/72656191
# Posted by Arcyno, modified by community. See post 'Timeline' for change history
# Retrieved 2026-09-09, License - CC BY-SA 4.0
def makePairing(num_teams):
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

        schedule[f'Week {round}'] = round_pairings
        inputList = inputList[0:1] + inputList[2:] + inputList[1:2]

    return json.dump(schedule, open(JSON_DIR / f'{num_teams}_team_schedule.json', 'w'))