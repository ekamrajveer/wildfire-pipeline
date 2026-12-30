"""Fetch current active fires from CWFIS and load them into PostgreSQL."""

import hashlib
import json
import os
import urllib.request
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

SOURCE_URL = (
    "https://cwfis.cfs.nrcan.gc.ca/geoserver/public/ows"
    "?service=WFS&version=1.0.0&request=GetFeature"
    "&typeName=public:activefires_current&outputFormat=json&srsName=EPSG:4326"
)
SCHEMA = Path(__file__).with_name("schema.sql")


def fetch(url: str = SOURCE_URL) -> dict:
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def parse(payload: dict) -> list[dict]:
    """Return the features, failing loudly if the response is not what we expect."""
    if payload.get("type") != "FeatureCollection":
        raise ValueError("response is not a GeoJSON FeatureCollection")
    return payload["features"]


def content_hash(feature: dict) -> str:
    # Hash only the data. The server's feature "id" may change between requests.
    body = {"p": feature.get("properties"), "g": feature.get("geometry")}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def load(conn: psycopg.Connection, features: list[dict]) -> int:
    """Insert new or changed records in one transaction. Returns how many were new."""
    inserted = 0
    with conn.transaction():
        conn.execute(SCHEMA.read_text())
        for feature in features:
            row = conn.execute(
                """
                INSERT INTO raw_active_fires (content_hash, properties, geometry)
                VALUES (%s, %s, %s)
                ON CONFLICT (content_hash) DO UPDATE SET last_seen_at = now()
                RETURNING (xmax = 0)
                """,
                (
                    content_hash(feature),
                    Jsonb(feature.get("properties") or {}),
                    Jsonb(feature.get("geometry")),
                ),
            ).fetchone()
            inserted += row[0]
        conn.execute(
            "INSERT INTO ingest_runs (fetched, inserted) VALUES (%s, %s)",
            (len(features), inserted),
        )
    return inserted


def main() -> None:
    features = parse(fetch())
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
        inserted = load(conn, features)
    print(f"fetched={len(features)} new={inserted}")


if __name__ == "__main__":
    main()
