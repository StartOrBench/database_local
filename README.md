# database_local

# Local DB setup 

## requirements 
python 
local postgresSQL instance 


/database_local/.env : file with the following properties.

PGHOST=localhost
PGPORT=5432
PGUSER=postgres
PGPASSWORD=postgres
PGDATABASE=startorbench



## running  
run```python3 db_setup.py```
run```python3 db_seed.py```

## Workflow of script 
makes connection to db -> finds "sql" folder -> manually set a sequence for the scripts to run i.e. db creation first -> schemas with child dependents -> rest of schemas -> local seeds


## File Structure

/sql 
    /db/     -- creation of database and any permission scopes 
    /schema/ -- schema files to be created ( schemas with dependents must be noted )
    /seeds/  -- local seeds with dummy data 


## troubleshooting

* do you have a local instance of Postgres running? 
* do you have a .env file and is it setup correctly? 
* are all language requirements met? i.e. is your python library out of date (node)


## Database Schema Overview

### User & Auth Tables

**`users`**
Houses all registered application users. Stores credentials, display info, and timestamps. This is the root identity table — everything user-related traces back here.

**`roles`**
Stores the available permission roles in the system (e.g. `ADMIN`, `USER`, `SERVICE`). Each role has a name and optional description.

**`user_roles`** *(join table)*
Links users to their assigned roles. Joins `users` → `roles` via `(user_id, role_id)`. A user can have multiple roles, and a role can belong to many users.

---

### NFL Data Tables

**`nfl_teams`**
Houses every NFL team and their metadata — city, nickname, coaches, schemes, colors, logo URL, bye week, and conference/division info. This is the anchor for all team-related data.

**`nfl_player_id_link`**
Stores a player's IDs across multiple external platforms (Sleeper, Yahoo, ESPN, NFL.com, etc.). Acts as a universal ID bridge so the same player can be looked up from any data source.

**`nfl_players`**
Houses core player info — name, position, jersey number, physical attributes, status, and headshot. Links to `nfl_player_id_link` (for cross-platform IDs) and `nfl_teams` (for current team).

**`nfl_defenses`**
Represents an NFL team's defense as a fantasy-rosterable unit. Each row ties a `def_id` to a team abbreviation. Links to `nfl_teams`.

**`nfl_player_season_stats`**
Houses aggregated season-level stats for each player — passing, rushing, receiving, fantasy points, and efficiency metrics. Links to `nfl_players`. Primary key is `(player_id, season)`.

**`nfl_player_weekly_stats`**
Houses the same stat categories as season stats but broken down by individual game week. Links to `nfl_players`. Primary key is `(player_id, season, week)`.

---

### Fantasy Tables

**`fantasy_leagues`**
Houses each fantasy league — its name, season, roster size, team count, and IDs imported from an external league hosting API (e.g. Sleeper). Draft and rules fields are placeholders for future FKs.

**`fantasy_team_info`**
Houses each user's team within a league — team name, owner name, win/loss record, and total points. Links to `users` (who owns the team) and `fantasy_leagues` (which league it belongs to). Primary key is `(user_id, user_team_id)`.

**`fantasy_rosters`** *(join table)*
Links players and defenses to a fantasy team's roster. Joins `fantasy_team_info` → `nfl_players` and `nfl_defenses`. Each row represents a single roster slot, with a flag for whether that player/defense is a starter.

---

### Relationship Summary

```
users ──< user_roles >── roles
users ──< fantasy_team_info >── fantasy_leagues
fantasy_team_info ──< fantasy_rosters >── nfl_players
                                      └── nfl_defenses
nfl_players ──── nfl_player_id_link
nfl_players ──< nfl_player_season_stats
nfl_players ──< nfl_player_weekly_stats
nfl_teams ───── nfl_players
nfl_teams ───── nfl_defenses
```


