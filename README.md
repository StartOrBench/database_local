# database_local

Local Postgres database + data pipeline for **Start or Bench (SOB)**, a fantasy football app.

This repo pulls real NFL data (nflverse, SportsDataIO, ESPN) and fantasy league data (Sleeper, ESPN Fantasy), cleans it into CSVs, and loads it into a local Postgres database named `startorbench`. Everything is driven from one interactive admin menu, `main.py`.

---

## Table of Contents

1. [Requirements](#requirements)
2. [Setup](#setup)
3. [Running `main.py`](#running-mainpy)
4. [Pipeline: fetch → clean → seed](#pipeline-fetch--clean--seed)
5. [Database Schema](#database-schema)
6. [Project Structure](#project-structure)
7. [Tests](#tests)
8. [Known Gaps / TODO](#known-gaps--todo)
9. [Troubleshooting](#troubleshooting)

---

## Requirements

| Requirement | Notes |
|---|---|
| Python **3.10+** | Developed on 3.12. The code uses `str \| None` type hints. |
| PostgreSQL | A local instance, running. The user needs the `CREATE DATABASE` privilege. The `pgcrypto` extension is enabled automatically (used for `gen_random_uuid()`). |
| SportsDataIO API key | Needed for `AllPlayers` / `AllTeams`. |
| Internet access | Every fetch step calls an external API. |

Python packages are listed in [`requirements.txt`](requirements.txt):

| Package | Used for |
|---|---|
| `psycopg[binary]` | Postgres driver (`COPY`, safe identifiers) |
| `python-dotenv` | Loading `.env` |
| `pandas`, `numpy` | Cleaning and reshaping data |
| `nflreadpy` (+ `polars`) | nflverse stats, player IDs, bios, teams, rosters |
| `requests` | SportsDataIO, ESPN scoreboard |
| `httpx` | Sleeper API |
| `espn-api` | ESPN Fantasy leagues |
| `questionary` | The `main.py` menu |
| `pytest`, `pytest-postgresql` | Test fixtures |

---

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt
```

**3. Create a `.env` file** in the repo root (it's gitignored):

```dotenv
PGHOST=localhost
PGPORT=5432
PGUSER=postgres
PGPASSWORD=postgres
PGDATABASE=startorbench

# SportsDataIO key, used by python/data_fetch.py
API_KEY=your_sportsdataio_key
```

**4. Make sure Postgres is running**, for example with `brew services start postgresql` or `pg_isready`.

---

## Running `main.py`

Run it from the repo root:

```bash
python3 main.py
```

You get an arrow-key menu:

```
? === SOB Admin ===
 » Destroy DB
   Clear table data
   Create new DB
   Seed DB
   Pull New Week
   Exit
```

| Option | What it does | Script |
|---|---|---|
| **Destroy DB** | Asks for confirmation, kills open connections, then `DROP DATABASE startorbench`. | `python/db_destroy.py` |
| **Clear table data** | Asks for confirmation, then `TRUNCATE ... RESTART IDENTITY CASCADE` on every table in `public`. `flyway_schema_history` is skipped. Tables are kept. | `python/db_clear.py` |
| **Create new DB** | Creates the `startorbench` database if it's missing and enables `pgcrypto`. **It does not create tables** (see below). | `python/db_create.py` |
| **Seed DB** | Runs the full fetch → clean → seed pipeline. **Prompts for a Sleeper username and season.** | see [Pipeline](#pipeline-fetch--clean--seed) |
| **Pull New Week** | Placeholder that isn't implemented yet. | — |
| **Exit** | Quits. Ctrl-C at the menu also exits. | — |

If one action throws an error, it's logged and you go back to the menu.

### First-time run (from nothing to a seeded DB)

"Create new DB" only creates the empty database. The tables come from **either** the API project's Flyway migrations **or** this repo's SQL runner:

```bash
# 1. Create the DB and all tables from sql/schema (in dependency order)
python3 python/db_setup.py

# 2. Build the NFL scoreboard CSV. Seed DB reads it, but doesn't generate it.
python3 python/nfl_schedule_fetch_clean.py

# 3. Seed
python3 main.py        # → Seed DB
```

### Re-seeding

The NFL loaders in `nfl_seed.py` use plain `COPY`, so they fail with unique violations when their tables already have rows. The league loaders in `league_seed.py` are safe to re-run. To reload everything:

```
python3 main.py  →  Clear table data  →  Seed DB
```

To start completely fresh: **Destroy DB** → `python3 python/db_setup.py` → **Seed DB**.

Logs go to the console and to `database.log` in the current working directory.

---

## Pipeline: fetch → clean → seed

Each source goes through three stages. First, raw API responses are written to `json/` or `csv/`. Next, a clean step rewrites those files into table-shaped CSVs. Finally, a seed step bulk-loads the CSVs into Postgres with `COPY`.

```mermaid
flowchart LR
    subgraph Sources
        NV[nflverse<br/>nflreadpy]
        SD[SportsDataIO]
        SL[Sleeper API]
        EF[ESPN Fantasy<br/>espn-api]
        ES[ESPN Scoreboard]
    end

    subgraph Fetch
        DF[data_fetch.py]
        SF[sleeper_fetch.py]
        EFC[espn_fetch_clean.py]
        NSF[nfl_schedule_fetch_clean.py]
    end

    subgraph Clean
        NC[nfl_clean.py]
        SC[sleeper_clean.py]
    end

    subgraph Seed
        NS[nfl_seed.py]
        LS[league_seed.py]
        SG[schedule_generator_seed.py]
    end

    NV --> DF
    SD --> DF
    DF -->|csv/nfl| NC --> NS
    SL --> SF -->|json/sleeper| SC -->|csv/sleeper| LS
    EF --> EFC -->|csv/espn| LS
    ES --> NSF -->|csv/nfl/season_schedule.csv| NS
    NS --> PG[(startorbench)]
    LS --> PG
    SG --> PG
```

**Seed DB** runs these steps in order:

| # | Step | Reads | Writes |
|---|---|---|---|
| 1 | `data_fetch.main()` | nflverse, SportsDataIO | `csv/nfl/*.csv`: player stats (seasonal 2010–2026, weekly 2020–2026), team stats, `playerids`, `player_info`, `team_info`, `rosters`, `AllPlayers`, `AllTeams` |
| 2 | `nfl_clean.main()` | `csv/nfl/*` | Same files, rewritten: columns trimmed and renamed, types cast, SportsDataIO merged with nflverse |
| 3 | `nfl_seed.main()` | `csv/nfl/*` | `nfl_team_info`, `nfl_defenses`, `nfl_player_id_link`, `nfl_player_info`, `users` (creates `fakeuser`), player stats, `nfl_player_projected_stats`, team stats, `nfl_scoreboard` |
| 4 | `sleeper_fetch.main()` | Sleeper API (**interactive**: username + season) | `json/sleeper/*.json` |
| 5 | `sleeper_clean.main()` | `json/sleeper/*` | `csv/sleeper/SleeperUserLeagues.csv`, `SleeperLeague<id>Rosters.csv`, `SleeperLeague<id>TeamInfo.csv` |
| 6 | `espn_fetch_clean.main()` | ESPN Fantasy | `csv/espn/league<id>{LeagueInfo,TeamInfo,RosterInfo}.csv` |
| 7 | `league_seed.main()` | `csv/sleeper/*`, `csv/espn/*` | `fantasy_leagues`, `fantasy_team_info`, `fantasy_rosters` |
| 8 | `schedule_generator_seed.makePairing(3, 4)` | — | `json/league_schedules/league3_schedule.json`: an 18-week round-robin for 4 teams |
| 9 | `schedule_generator_seed.convert_schedule(3, 2026)` | the schedule JSON, `fantasy_team_info` | `csv/leagues/league3_2026_{schedule,matchups}.csv` → `fantasy_league_schedule`, `schedule_matchups` |

### How IDs are resolved during seeding

Each data source uses its own player IDs, so everything is joined through `nfl_player_id_link`:

| Source | Joined on |
|---|---|
| SportsDataIO players | `fantasy_data_id` |
| nflverse stats | `gsis_id` |
| Sleeper rosters | `sleeper_id` |
| ESPN rosters | `espn_id` |

Team defenses don't have player IDs. Sleeper and ESPN rosters store the team abbreviation instead, and seeding matches it to `nfl_defenses.team_abbr`. ESPN's `WSH` is mapped to `WAS`.

A league team is linked to the SOB user `fakeuser` only when its Sleeper or ESPN owner ID matches the configured one (`sleeper_id` / `espn_user_id` in `league_seed.py`). Every other team gets `user_id = NULL`.

---

## Database Schema

The DDL lives in `sql/schema/`. `python/db_setup.py` runs the files in the order set by `RUN_ORDER`, parents before children. The `v1__`/`v2__`/`v3__` prefixes follow Flyway's naming convention for tables with dependents.

### Entity-Relationship Diagram

Only keys and the main columns are shown. The stats tables have about 130 stat columns each. Solid lines are enforced foreign keys; dotted lines are logical joins with no FK.

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : grants
    users |o--o{ fantasy_team_info : owns
    fantasy_leagues ||--o{ fantasy_team_info : contains
    fantasy_team_info ||--o{ fantasy_rosters : "roster_id"
    nfl_player_info |o--o{ fantasy_rosters : "player slot"
    nfl_defenses |o--o{ fantasy_rosters : "defense slot"

    nfl_player_id_link ||--o| nfl_player_info : "player_id"
    nfl_team_info |o--o{ nfl_player_info : "team_key"
    nfl_team_info ||--|| nfl_defenses : "team_abbr"
    nfl_player_info ||--o{ nfl_player_weekly_stats : ""
    nfl_player_info ||--o{ nfl_player_seasonal_stats : ""
    nfl_player_info ||--o{ nfl_player_projected_stats : ""
    nfl_team_info ||--o{ nfl_team_weekly_stats : "team_id"
    nfl_team_info ||--o{ nfl_team_seasonal_stats : "team_id"
    nfl_team_info ||..o{ nfl_scoreboard : "home/away_team (no FK)"

    users {
        uuid user_id PK
        text email
        text username UK
        text password
    }
    roles {
        bigserial role_id PK
        varchar name UK
    }
    user_roles {
        uuid user_id PK,FK
        bigint role_id PK,FK
    }
    fantasy_leagues {
        bigint league_id PK "identity"
        bigint external_id UK "with provider, season"
        varchar provider UK "SOB | sleeper | espn"
        int season UK
        varchar league_name
        varchar visibility "PRIVATE | PUBLIC"
        varchar join_policy "OPEN | COMMISSIONER_INVITE"
        int roster_size
        int num_teams
        int current_week
        jsonb league_rules
    }
    fantasy_team_info {
        uuid user_team_id PK
        bigint league_id FK
        uuid user_id FK "nullable"
        int provider_team_id
        numeric tot_points
        int wins
        int losses
        varchar team_name
    }
    fantasy_rosters {
        serial id PK
        uuid roster_id FK
        uuid player_id FK "null for defense"
        uuid def_id FK "null for player"
        bool is_starter
    }
    nfl_player_id_link {
        uuid player_id PK
        bigint mfl_id UK
        text gsis_id
        bigint sleeper_id
        bigint espn_id
        bigint fantasy_data_id
        bigint yahoo_id "and ~10 more"
    }
    nfl_player_info {
        uuid player_id PK,FK
        text team_key FK
        text full_name
        text position
        text status
        text headshot_url
    }
    nfl_team_info {
        uuid team_id PK
        text team_key UK
        text full_name
        text conference
        text division
        int bye_week
    }
    nfl_defenses {
        uuid def_id PK
        varchar team_abbr FK,UK
    }
    nfl_player_weekly_stats {
        uuid player_id PK,FK
        int season PK
        int week PK
        text team
        text opponent_team
        numeric fantasy_points_ppr
    }
    nfl_player_seasonal_stats {
        uuid player_id PK,FK
        int season PK
        text season_type "REG | POST | REG+POST"
        numeric fantasy_points_ppr
    }
    nfl_player_projected_stats {
        uuid player_id PK,FK
        int season PK
        int week PK
        numeric actual_points
        numeric proj_points
    }
    nfl_team_weekly_stats {
        uuid team_id PK,FK
        int season PK
        int week PK
    }
    nfl_team_seasonal_stats {
        uuid team_id PK,FK
        int season PK
    }
    nfl_scoreboard {
        bigint gameid PK
        int season
        int week
        timestamptz game_datetime
        varchar game_state "pre | in | post"
        varchar home_team
        int home_score
        varchar away_team
        int away_score
    }
```

### Table creation order (`db_setup.RUN_ORDER`)

```
 #   file                            depends on
 1.  v1__nfl_player_id_link          —
 2.  v2__fantasy_leagues             —
 3.  v3__users                       —
 4.  roles                           —
 5.  user_roles                      users, roles
 6.  nfl_team_info                   —
 7.  nfl_player_info                 nfl_player_id_link, nfl_team_info
 8.  nfl_defenses                    nfl_team_info
 9.  fantasy_team_info               fantasy_leagues, users
10.  fantasy_rosters                 fantasy_team_info, nfl_player_info, nfl_defenses
11.  nfl_player_weekly_stats         nfl_player_info
12.  nfl_player_seasonal_stats       nfl_player_info
13.  nfl_player_projected_stats      nfl_player_info
14.  nfl_team_weekly_stats           nfl_team_info
15.  nfl_team_seasonal_stats         nfl_team_info
16.  nfl_scoreboard                  —
```

---

### User & Auth

**`users`**: One row per registered SOB user. `user_id` is a UUID and the root of every user relationship. `username` is unique. `password` is stored as plain text for now; local dev only. Seeding creates one user, `fakeuser`.

**`roles`**: The permission roles: `ADMIN`, `USER`, `SERVICE`. `name` is unique.

**`user_roles`** *(join table)*: Many-to-many link between users and roles. PK is `(user_id, role_id)`. Deleting either side cascades.

---

### NFL Reference Data

**`nfl_player_id_link`**: The **universal player ID bridge**, and the most important table for joins. It has one row per player from nflverse's `ff_playerids`, with a generated internal `player_id` UUID and that player's ID on each outside platform: MFL, Sportradar, FantasyPros, GSIS, PFF, Sleeper, NFL.com, ESPN, Yahoo, CBS, PFR, CFBRef, Rotowire, Rotoworld, STATS, and FantasyData.
- `mfl_id` is **unique**. It's the natural key of the source dataset, with 100% coverage and no duplicates.
- There are partial indexes on `gsis_id`, `sleeper_id`, `espn_id`, and `fantasy_data_id`, the four IDs seeding joins on.

**`nfl_player_info`**: Player bio and status: name, position, position category, jersey number, active/status, height, weight, birthdate, experience, headshot, college, and draft year/round/pick/team. It's built from SportsDataIO merged with nflverse.
- `player_id` is both the PK and an FK to `nfl_player_id_link`, so it has 0 or 1 rows per linked ID.
- `team_key` → `nfl_team_info.team_key`. It's NULL for free agents.

**`nfl_team_info`**: One row per NFL team: city, nickname, conference, division, bye week, coaching staff, offensive/defensive schemes, four brand colors, and logo/wordmark URLs.
- `team_id` (UUID) is the PK. Stats tables reference it.
- `team_key` (e.g. `KC`, `WAS`) is unique. Players and defenses reference it.

**`nfl_defenses`**: An NFL team's defense/special teams as a **fantasy-rosterable unit**. It has 32 rows, one per `team_abbr` (unique, FK → `nfl_team_info.team_key`). The table exists so a roster slot can point at either a player or a defense.

**`nfl_scoreboard`**: The NFL game schedule and live scores from ESPN's scoreboard API. There's one row per game (`gameid` PK) with season, week, kickoff time, state (`pre`/`in`/`post`), status (`STATUS_SCHEDULED`, `STATUS_FINAL`, …), period, clock, and home/away teams and scores. Team columns are plain abbreviations with **no FK**. ESPN uses `WSH`, not `WAS`.

---

### NFL Stats

All four stats tables share the same set of about 130 columns from nflverse:

| Group | Example columns |
|---|---|
| Passing | `completions`, `attempts`, `passing_yards`, `passing_tds`, `passing_interceptions`, `sacks_suffered`, `passing_epa`, `passing_cpoe`, `pacr`, `passing_10/16/20/40` |
| Rushing | `carries`, `rushing_yards`, `rushing_tds`, `rushing_fumbles_lost`, `rushing_epa`, `rushing_10/12/20/40` |
| Receiving | `receptions`, `targets`, `receiving_yards`, `receiving_tds`, `racr`, `target_share`, `air_yards_share`, `wopr` |
| Defense | `def_tackles_solo`, `def_sacks`, `def_interceptions`, `def_tds`, `def_safeties`, `def_*_blocks` |
| Fumbles / misc | `fumbles_total`, `fumbles_lost_total`, `fumble_recovery_*`, `penalties`, `special_teams_tds` |
| Returns | `punt_returns`, `kickoff_returns`, `*_return_yards` |
| Kicking | `fg_made`, `fg_att`, `fg_long`, `fg_pct`, `fg_made_0_19` … `fg_made_60_`, `fg_*_list`, `pat_made`, `pat_att` |
| Punting | `pt_att`, `pt_yards`, `pt_inside_20`, `pt_touchback`, `pt_net_yards` |
| Fantasy *(player tables only)* | `fantasy_points`, `fantasy_points_ppr` |

| Table | Primary key | Grain | Extra columns | Loaded seasons |
|---|---|---|---|---|
| **`nfl_player_weekly_stats`** | `(player_id, season, week)` | one player, one game week | `season_type`, `team`, `opponent_team` | 2020–2026 |
| **`nfl_player_seasonal_stats`** | `(player_id, season)` | one player, one season | `games`, `team`, `season_type` | 2010–2026 |
| **`nfl_team_weekly_stats`** | `(team_id, season, week)` | one team, one game week | `opponent_team`, `timeouts` | 2020–2026 |
| **`nfl_team_seasonal_stats`** | `(team_id, season)` | one team, one season | `games`, `timeouts` | 2010–2026 |

Postseason weeks continue the regular-season numbering (up to week 22), so REG and POST rows never collide on `week`. Seasonal rows are fetched with `summary_level='reg+post'`, which gives one row per player-season.

**`nfl_player_projected_stats`**: `(player_id, season, week)` → `actual_points` and `proj_points`. For now this is a stand-in: the projection is the player's **2025 average PPR points**, stored for 2025 week 14 only.

---

### Fantasy

**`fantasy_leagues`**: One row per fantasy league. A league is either native to SOB (`provider = 'SOB'`) or imported from `sleeper` or `espn`.
- `league_id` is an identity `bigint` PK.
- `(provider, external_id, season)` is unique, so a re-import can't duplicate a league.
- `visibility` is `PRIVATE`/`PUBLIC` and `join_policy` is `OPEN`/`COMMISSIONER_INVITE`. Both have CHECK constraints.
- `league_rules` is `jsonb` and holds the scoring settings. `commissioner_id` and `draft_id` are placeholders for future FKs.

**`fantasy_team_info`**: One fantasy team within a league: team name, owner name, wins, losses, total points.
- `user_team_id` (UUID) is the PK.
- `league_id` → `fantasy_leagues`.
- `user_id` → `users`, and is **nullable**. Imported leagues include other people's teams that don't have an SOB account. On user delete it's set to NULL.
- `provider_team_id` is the team's ID on Sleeper or ESPN. `(league_id, provider_team_id)` is unique.
- `(user_id, league_id)` is unique, so a user has at most one team per league.

**`fantasy_rosters`**: One row per **roster slot**.
- `roster_id` → `fantasy_team_info.user_team_id`.
- Exactly one of `player_id` (→ `nfl_player_info`) or `def_id` (→ `nfl_defenses`) is set.
- `is_starter` separates starters from bench/IR.
- Unique on `(roster_id, player_id)`, plus a partial unique index on `(roster_id, def_id)`.
- Re-seeding a team deletes and reloads all of its slots.

**`fantasy_league_schedule`** / **`schedule_matchups`**: League weeks and head-to-head pairings, written by `schedule_generator_seed.py`. A schedule row is `(schedule_id, league_id, season, week)`. A matchup is `(schedule_id, home, away)`, where home and away are `user_team_id`s. ⚠️ **These tables don't have DDL in `sql/schema/` yet**, so see [Known Gaps](#known-gaps--todo).

---

### Example queries

```sql
-- A fantasy team's starting lineup, with this week's points
SELECT t.team_name, p.full_name, p.position, w.fantasy_points_ppr
FROM fantasy_rosters r
JOIN fantasy_team_info t ON t.user_team_id = r.roster_id
JOIN nfl_player_info  p  ON p.player_id    = r.player_id
LEFT JOIN nfl_player_weekly_stats w
       ON w.player_id = p.player_id AND w.season = 2026 AND w.week = 1
WHERE r.is_starter;

-- Find the internal player_id from a Sleeper ID
SELECT player_id FROM nfl_player_id_link WHERE sleeper_id = 4046;
```

---

## Project Structure

```
database_local/
├── main.py                        # Interactive admin menu (entry point)
├── requirements.txt
├── .env                           # Your local config (gitignored)
├── python/
│   ├── db.py                      # connect() helper + logging setup
│   ├── db_create.py               # Create DB + pgcrypto (no tables)
│   ├── db_setup.py                # Create DB + run sql/schema in RUN_ORDER
│   ├── db_clear.py                # TRUNCATE all tables
│   ├── db_destroy.py              # DROP DATABASE
│   ├── db_fresh.py                # DROP all tables (standalone, not in the menu)
│   ├── data_fetch.py              # nflverse + SportsDataIO → csv/nfl
│   ├── nfl_clean.py               # Clean csv/nfl in place
│   ├── nfl_schedule_fetch_clean.py# ESPN scoreboard → csv/nfl/season_schedule.csv
│   ├── nfl_seed.py                # csv/nfl → NFL tables + fakeuser
│   ├── sleeper_fetch.py           # Sleeper API → json/sleeper
│   ├── sleeper_clean.py           # json/sleeper → csv/sleeper
│   ├── espn_fetch_clean.py        # ESPN Fantasy → csv/espn
│   ├── league_seed.py             # csv/sleeper + csv/espn → fantasy tables
│   └── schedule_generator_seed.py # Round-robin schedule → schedule tables
├── sql/
│   ├── db/                        # CREATE / DROP DATABASE scripts
│   ├── schema/                    # One CREATE TABLE per file
│   └── seed/core.sql              # Sample user insert (not used by the pipeline)
├── csv/                           # Cleaned, table-shaped data (nfl, sleeper, espn, leagues)
├── json/
│   ├── sleeper/                   # Raw Sleeper API responses
│   ├── league_schedules/          # Generated round-robin schedules
│   └── scoring/                   # Scoring rules (ESPN formats) + sample payloads
└── tests/
    └── conftest.py                # pytest-postgresql fixture
```

---

## Tests

`tests/conftest.py` creates a `postgresql` fixture. It connects to your **existing** local Postgres using the `.env` credentials, creates a throwaway `startorbench_test` database, and loads every file in `db_setup.RUN_ORDER` into it.

```bash
pytest
```

---

## Known Gaps / TODO

- **Schedule tables have no DDL.** `fantasy_league_schedule` and `schedule_matchups` aren't in `sql/schema/` or `RUN_ORDER`. Unless they already exist (e.g. from Flyway), steps 8–9 of Seed DB log an error and skip the inserts.
- **Schedule generation is hardcoded** to `league_id = 3` with 4 teams and season 2026.
- **`nfl_seed.py` isn't idempotent.** Run *Clear table data* before re-seeding. `UPSERT_PLAN.md` describes the planned fix.
- **Seed DB doesn't refresh the scoreboard.** Run `nfl_schedule_fetch_clean.py` separately.
- **Sleeper league files are hardcoded** in `sleeper_clean.main()`, and ESPN league settings are hardcoded in `espn_fetch_clean.main()` and `league_seed.py`.
- **Pull New Week** isn't implemented.
- **Projections** are a placeholder (2025 season average).
- `user_roles.sql` is missing `IF NOT EXISTS`, so re-running `db_setup.py` on an existing DB fails at that file.

---

## Troubleshooting

| Symptom | Check |
|---|---|
| `connection refused` | Is Postgres running? Do `PGHOST`/`PGPORT` in `.env` match it? |
| `int() argument must be ... NoneType` on import | `.env` is missing or `PGPORT` isn't set. Run from the repo root so `.env` is found. |
| `relation "..." does not exist` | Tables were never created. Run `python3 python/db_setup.py`. |
| `duplicate key value violates unique constraint` during Seed DB | The tables already have data. Run **Clear table data** first. |
| `permission denied to create database` | Your `PGUSER` needs the `CREATEDB` privilege. |
| SportsDataIO `401` | `API_KEY` is missing or invalid in `.env`. |
| ESPN league step logs an error | The `swid`/`espn_s2` cookies have expired. |
| `ModuleNotFoundError` | Activate the venv and `pip install -r requirements.txt`. |
