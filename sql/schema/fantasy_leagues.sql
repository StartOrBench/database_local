create table if not exists fantasy_leagues(
    /* want to keep this as imported from league hosting APIs so we
     are not storing duplicate leagues*/
    league_id bigint primary key not null,
    season int not null,
    league_name varchar(100) not null,
    roster_size int not null,
    num_teams int not null,
    current_week int not null,
    league_rules int, --fk eventually
    draft_id bigint, --fk eventually
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);