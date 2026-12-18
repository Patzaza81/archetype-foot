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
    required = {"home", "away", "date", "gh", "ga", "competition", "home_country", "away_country", "continent", "level", "full_time"}
    missing = sorted(required - columns)
    if missing:
        raise RuntimeError(f"Colonnes attendues absentes: {missing}")

    summary = con.execute(
        """
        SELECT continent, competition,
               COUNT(*) AS matches,
               COUNT(*) FILTER (WHERE full_time = 'F') AS regular_time_matches,
               COUNT(*) FILTER (WHERE full_time = 'E') AS extra_time_matches,
               COUNT(*) FILTER (WHERE full_time = 'P') AS penalty_matches,
               COUNT(*) FILTER (WHERE gh IS NULL OR ga IS NULL) AS missing_scores,
               COUNT(*) FILTER (WHERE competition IS NOT NULL AND lower(coalesce(home_country, '')) = lower(competition)) AS home_country_matches,
               COUNT(*) FILTER (WHERE competition IS NOT NULL AND lower(coalesce(away_country, '')) = lower(competition)) AS away_country_matches,
               COUNT(*) FILTER (
                   WHERE competition IS NOT NULL
                     AND lower(coalesce(home_country, '')) = lower(competition)
                     AND lower(coalesce(away_country, '')) = lower(competition)
               ) AS both_country_matches,
               COUNT(DISTINCT home_country) AS home_country_labels,
               COUNT(DISTINCT away_country) AS away_country_labels,
               MIN(TRY_CAST(date AS DATE)) AS first_date,
               MAX(TRY_CAST(date AS DATE)) AS last_date,
               COUNT(DISTINCT YEAR(TRY_CAST(date AS DATE))) AS calendar_years
        FROM read_parquet(?)
        WHERE level = 'national'
          AND continent IN ('Africa', 'Asia')
        GROUP BY continent, competition
        ORDER BY continent, competition
        """,
        [str(parquet)],
    ).fetchall()
    mismatch_samples = con.execute(
        """
        SELECT continent, competition, date, home, away, home_country, away_country, gh, ga
        FROM read_parquet(?)
        WHERE level = 'national'
          AND continent IN ('Africa', 'Asia')
          AND (
              competition IS NULL
              OR lower(coalesce(home_country, '')) <> lower(competition)
              OR lower(coalesce(away_country, '')) <> lower(competition)
          )
        ORDER BY continent, competition, date
        LIMIT 100
        """,
        [str(parquet)],
    ).fetchall()
    rows = [
        {
            "continent": r[0], "competition": r[1],
            "matches": r[2], "regular_time_matches": r[3],
            "extra_time_matches": r[4], "penalty_matches": r[5],
            "missing_scores": r[6], "home_country_matches": r[7],
            "away_country_matches": r[8], "both_country_matches": r[9],
            "home_country_labels": r[10], "away_country_labels": r[11],
            "first_date": str(r[12]) if r[12] else None,
            "last_date": str(r[13]) if r[13] else None,
            "calendar_years": r[14],
        }
        for r in summary
    ]
    mismatch_rows = [
        {
            "continent": r[0], "competition": r[1],
            "date": str(r[2]) if r[2] else None,
            "home": r[3], "away": r[4],
            "home_country": r[5], "away_country": r[6],
            "home_goals": r[7], "away_goals": r[8],
        }
        for r in mismatch_samples
    ]
    first_date = min((r["first_date"] for r in rows if r["first_date"]), default=None)
    last_date = max((r["last_date"] for r in rows if r["last_date"]), default=None)
    totals = {
        "competitions": len(rows),
        "first_date": first_date,
        "last_date": last_date,
        "matches": sum(r["matches"] for r in rows),
        "regular_time_matches": sum(r["regular_time_matches"] for r in rows),
        "matches_with_both_countries_matching_competition": sum(r["both_country_matches"] for r in rows),
        "matches_with_country_mismatch": sum(r["matches"] - r["both_country_matches"] for r in rows),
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
        "scope": "national competitions in Africa and Asia; audited and selectively imported into a separate archive",
        "source_documentation": {
            "upstream_readme_period": "1888-2023",
            "observed_filtered_parquet_period": {"first_date": first_date, "last_date": last_date},
            "readme_end_date_older_than_parquet": bool(last_date and last_date > "2023-12-31"),
            "note": "The upstream README states 1888-2023, while the pinned Parquet rows in this Africa/Asia national subset extend beyond 2023. Actual dates are reported from the file; this does not imply complete seasonal coverage."
        },
        "limitations": [
            "The author warns that older matches may contain errors.",
            "Team merges, splits and dissolutions may not be resolved consistently.",
            "gh/ga may include extra time or penalty shoot-outs; only full_time='F' is suitable for a 90-minute goals-market outcome.",
            "No betting odds are supplied by this dataset.",
        ],
        "totals": totals,
        "competitions": rows,
        "country_mapping_mismatch_samples": mismatch_rows,
    }
    (out / "coverage_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(totals, ensure_ascii=False))
    return report


if __name__ == "__main__":
    audit()
