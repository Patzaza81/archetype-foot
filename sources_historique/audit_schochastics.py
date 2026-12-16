"""Audite la couverture Afrique/Asie du dataset public schochastics/football-data.
Aucun résultat n'est importé dans ARCHETYPE Foot par ce script : audit seulement.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

SOURCE_COMMIT = "6ba5e7e8f8657b6ccdeb0e89778765423f8d5aaf"
SOURCE_URL = (
    "https://raw.githubusercontent.com/schochastics/football-data/"
    f"{SOURCE_COMMIT}/data/results/games.parquet"
)
LICENSE = "ODC-BY-1.0"


def audit(destination: str = "data/schochastics") -> dict:
    try:
        import duckdb
    except ImportError as exc:
        raise RuntimeError("Installer duckdb pour lire le Parquet") from exc

    out = Path(destination)
    out.mkdir(parents=True, exist_ok=True)
    parquet = out / "games.parquet"
    request = urllib.request.Request(
        SOURCE_URL, headers={"User-Agent": "ARCHETYPE-Foot-open-data-audit/1.0"}
    )
    with urllib.request.urlopen(request, timeout=90) as response, parquet.open("wb") as target:
        while chunk := response.read(1024 * 1024):
            target.write(chunk)

    con = duckdb.connect()
    schema = con.execute(
        "DESCRIBE SELECT * FROM read_parquet(?)", [str(parquet)]
    ).fetchall()
    columns = {row[0] for row in schema}
    required = {"home", "away", "date", "gh", "ga", "competition", "home_country", "continent", "level", "full_time"}
    missing = sorted(required - columns)
    if missing:
        raise RuntimeError(f"Colonnes attendues absentes: {missing}")

    summary = con.execute(
        """
        SELECT continent, home_country AS country, competition,
               COUNT(*) AS matches,
               COUNT(*) FILTER (WHERE full_time = 'F') AS regular_time_matches,
               COUNT(*) FILTER (WHERE full_time = 'E') AS extra_time_matches,
               COUNT(*) FILTER (WHERE full_time = 'P') AS penalty_matches,
               COUNT(*) FILTER (WHERE gh IS NULL OR ga IS NULL) AS missing_scores,
               MIN(TRY_CAST(date AS DATE)) AS first_date,
               MAX(TRY_CAST(date AS DATE)) AS last_date,
               COUNT(DISTINCT YEAR(TRY_CAST(date AS DATE))) AS calendar_years
        FROM read_parquet(?)
        WHERE level = 'national'
          AND continent IN ('Africa', 'Asia')
        GROUP BY continent, home_country, competition
        ORDER BY continent, home_country, competition
        """,
        [str(parquet)],
    ).fetchall()
    rows = [
        {
            "continent": r[0], "country": r[1], "competition": r[2],
            "matches": r[3], "regular_time_matches": r[4],
            "extra_time_matches": r[5], "penalty_matches": r[6],
            "missing_scores": r[7],
            "first_date": str(r[8]) if r[8] else None,
            "last_date": str(r[9]) if r[9] else None,
            "calendar_years": r[10],
        }
        for r in summary
    ]
    totals = {
        "competitions": len(rows),
        "matches": sum(r["matches"] for r in rows),
        "regular_time_matches": sum(r["regular_time_matches"] for r in rows),
        "extra_time_matches": sum(r["extra_time_matches"] for r in rows),
        "penalty_matches": sum(r["penalty_matches"] for r in rows),
        "missing_scores": sum(r["missing_scores"] for r in rows),
    }
    report = {
        "source": "schochastics/football-data",
        "source_commit": SOURCE_COMMIT,
        "source_url": SOURCE_URL,
        "license": LICENSE,
        "license_url": "https://opendatacommons.org/licenses/by/1-0/",
        "attribution": "Dataset by schochastics, repository schochastics/football-data.",
        "scope": "national competitions in Africa and Asia; audit only, not imported",
        "limitations": [
            "The author warns that older matches may contain errors.",
            "Team merges, splits and dissolutions may not be resolved consistently.",
            "gh/ga may include extra time or penalty shoot-outs; only full_time='F' is suitable for a 90-minute goals-market outcome.",
            "No betting odds are supplied by this dataset.",
        ],
        "totals": totals,
        "competitions": rows,
    }
    (out / "coverage_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(totals, ensure_ascii=False))
    return report


if __name__ == "__main__":
    audit()
