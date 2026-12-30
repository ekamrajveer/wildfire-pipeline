# wildfire-pipeline

Collects Canadian active fire records from CWFIS into PostgreSQL, keeping a history of every change.

**Status:** early skeleton, built with AI help (Claude). Tested on made-up sample records only.
It has not yet been run against the live CWFIS service.

## Run it

    docker compose up -d
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt -r requirements-dev.txt
    export DATABASE_URL=postgresql://postgres:localdev@localhost:5432/wildfire
    python -m wildfire.ingest

On PowerShell, set the variable with `$env:DATABASE_URL = "..."`.

## Test it

Database tests drop and recreate tables, so use a separate throwaway database.

    docker compose exec db createdb -U postgres wildfire_test
    export TEST_DATABASE_URL=postgresql://postgres:localdev@localhost:5432/wildfire_test
    pytest

## Design choices

- **Raw first.** Store what the source sent, then clean it in a later layer.
- **Safe to rerun.** Records are keyed by a hash of their content.
- **All or nothing.** Each run is one transaction and is logged in `ingest_runs`.

## Known limits

- A record that goes A, B, then back to A is stored once per version, so order is not fully kept.
- No data quality checks, weather data, scheduling or API yet.

## Data

Canadian Forest Service, CWFIS. Natural Resources Canada, Open Government Licence - Canada.
