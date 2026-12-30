import copy
import json
import os
from pathlib import Path

import psycopg
import pytest

from wildfire.ingest import content_hash, load, parse

# Made-up records for testing. This is NOT real CWFIS output.
SAMPLE = json.loads((Path(__file__).parent / "fixtures" / "sample.json").read_text())


def test_parse_rejects_unexpected_response():
    with pytest.raises(ValueError):
        parse({"error": "service unavailable"})


def test_hash_ignores_server_id_but_not_data():
    first = parse(SAMPLE)[0]
    renamed = {**first, "id": "different"}
    grown = copy.deepcopy(first)
    grown["properties"]["hectares"] = 99
    assert content_hash(first) == content_hash(renamed)
    assert content_hash(first) != content_hash(grown)


@pytest.fixture
def conn():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set")
    with psycopg.connect(url, autocommit=True) as connection:
        # Only ever point this at a throwaway database.
        connection.execute("DROP TABLE IF EXISTS raw_active_fires, ingest_runs")
        yield connection


def test_rerun_adds_nothing_and_change_adds_one(conn):
    features = copy.deepcopy(parse(SAMPLE))
    assert load(conn, features) == 2
    assert load(conn, features) == 0
    features[0]["properties"]["hectares"] = 40
    assert load(conn, features) == 1
    assert conn.execute("SELECT count(*) FROM raw_active_fires").fetchone()[0] == 3
