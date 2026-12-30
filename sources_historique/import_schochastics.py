"""Importe un sous-ensemble contrôlé du dataset ODC-BY schochastics/football-data."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

SOURCE_REPO = "schochastics/football-data"
SOURCE_COMMIT = "6ba5e7e8f8657b6ccdeb0e89778765423f8d5aaf"
SOURCE_PATH = "data/results/games.parquet"
SOURCE_URL = f"https://github.com/{SOURCE_REPO}/blob/{SOURCE_COMMIT}/{SOURCE_PATH}"
LICENSE = "ODC-BY-1.0"
ATTRIBUTION = "Dataset by schochastics, repository schochastics/football-data."
MIN_COUNTRY_MATCH_RATIO = 0.95
MIN_DATE = date(2000, 1, 1)

ALIASES = {
    "china": "china-pr",
    "cabo-verde": "cape-verde-islands",
    "cape-verde": "cape-verde-islands",
    "cote-d-ivoire": "cote-divoire",
    "ivory-coast": "cote-divoire",
    "south-korea": "korea-republic",
    "uae": "united-arab-emirates",
    "eswatini": "swaziland",
    "dr-congo": "congo-dr",
    "democratic-republic-of-the-congo": "congo-dr",
    "democratic-republic-of-congo": "congo-dr",
    "congo-kinshasa": "congo-dr",
    "republic-of-the-congo": "congo",
}
COUNTRY_LABELS = {
    "china-pr": "China", "south-africa": "South Africa",
    "cote-divoire": "Côte d'Ivoire", "congo-dr": "DR Congo",
    "cape-verde-islands": "Cape Verde", "korea-republic": "South Korea",
    "united-arab-emirates": "United Arab Emirates", "swaziland": "Swaziland",
    "sao-tome-e-principe": "São Tomé and Príncipe", "reunion": "Réunion",
    "brunei-darussalam": "Brunei", "chinese-taipei": "Chinese Taipei",
    "macao": "Macao",
}


def country_key(value) -> str:
    raw = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode().lower()
    key = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    return ALIASES.get(key, key)


def country_label(key: str) -> str:
    return COUNTRY_LABELS.get(key, key.replace("-", " ").title())


def _as_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _snapshot_year(folder: str) -> int | None:
    if len(folder or "") == 4 and folder.isdigit() and int(folder) >= 1900:
        return int(folder)
    match = re.match(r"^(\d{2})", folder or "")
    if not match:
        return None
    yy = int(match.group(1))
    return 2000 + yy if yy < 70 else 1900 + yy


def earliest_existing_year(data_root: Path) -> dict[str, int]:
    earliest: dict[str, int] = {}
    manifest = data_root / "openfootball" / "manifest.json"
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for item in data.get("files", []):
                match = re.match(r"(\d{4})", Path(item.get("source_path", "")).name)
                key = country_key(item.get("country"))
                if match and key:
                    year = int(match.group(1))
                    earliest[key] = min(year, earliest.get(key, year))
        except (OSError, json.JSONDecodeError):
            pass

    fd_root = data_root / "football_data" / "snapshots"
    catalogues = sorted(fd_root.glob("*/catalogue.json")) + sorted(fd_root.glob("*/nouvelles_ligues/catalogue.json"))
    for path in catalogues:
        season_folder = path.parent.parent.name if path.parent.name == "nouvelles_ligues" else path.parent.name
        year = _snapshot_year(season_folder)
        if year is None:
            continue
        try:
            catalogue = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for entry in catalogue.get("entries", []):
            key = country_key(entry.get("country"))
            if key:
                earliest[key] = min(year, earliest.get(key, year))
    return earliest


def normalize_row(row: dict, *, cutoff_years: dict[str, int], quality_ratio: float) -> tuple[dict | None, str | None]:
    if row.get("level") != "national":
        return None, "niveau_non_national"
    if row.get("continent") not in {"Africa", "Asia"}:
        return None, "continent_non_cible"
    competition_raw = row.get("competition")
    comp = country_key(competition_raw)
    if not comp:
        return None, "competition_absente"
    if quality_ratio < MIN_COUNTRY_MATCH_RATIO:
        return None, "mapping_competition_trop_incoherent"
    home_country, away_country = country_key(row.get("home_country")), country_key(row.get("away_country"))
    if home_country != comp or away_country != comp:
        return None, "pays_equipes_incoherent"
    day = _as_date(row.get("date"))
    if day is None:
        return None, "date_absente"
    if day < MIN_DATE:
        return None, "avant_2000"
    if str(row.get("full_time") or "").upper() != "F":
        return None, "pas_90_minutes"
    home, away = str(row.get("home") or "").strip(), str(row.get("away") or "").strip()
    try:
        hg, ag = int(row.get("gh")), int(row.get("ga"))
    except (TypeError, ValueError):
        return None, "score_absent"
    if not home or not away or hg < 0 or ag < 0:
        return None, "score_ou_equipe_invalide"
    cutoff = cutoff_years.get(comp)
    if cutoff is not None and day.year >= cutoff:
        return None, "chevauchement_archive_existante"
    label = country_label(comp)
    return {
        "date": day.isoformat(), "country": label,
        "competition": "Top-tier national league",
        "competition_code": "SC-" + comp.upper(),
        "calendar_year": day.year,
        "home_team": home, "away_team": away,
        "full_time_home_goals": hg, "full_time_away_goals": ag,
        "half_time_home_goals": None, "half_time_away_goals": None,
        "result_status": "played", "full_time_status": "F",
        "source": SOURCE_REPO, "source_path": SOURCE_PATH, "source_url": SOURCE_URL,
        "source_license": LICENSE, "source_attribution": ATTRIBUTION,
        "source_date_status": "EXPLICIT_DATE", "source_coverage_status": "NOT_MEASURED",
        "source_mapping_status": "COUNTRY_MATCH_GE_95",
        "source_mapping_ratio": round(quality_ratio, 5),
        "source_continent": row.get("continent"),
        "source_competition": str(competition_raw),
        "source_cutoff_year": cutoff,
    }, None


def import_parquet(source: Path, destination: Path, data_root: Path = Path("data")) -> dict:
    import duckdb

    con = duckdb.connect()
    columns = ["date", "home", "away", "gh", "ga", "competition", "home_country", "away_country", "continent", "level", "full_time"]
    query = f"SELECT {', '.join(columns)} FROM read_parquet(?) WHERE level='national' AND continent IN ('Africa','Asia')"
    source_rows = [dict(zip(columns, row)) for row in con.execute(query, [str(source)]).fetchall()]
    con.close()

    total_by_comp, clean_by_comp = Counter(), Counter()
    for row in source_rows:
        comp = country_key(row.get("competition"))
        if not comp:
            continue
        total_by_comp[comp] += 1
        if country_key(row.get("home_country")) == comp and country_key(row.get("away_country")) == comp:
            clean_by_comp[comp] += 1
    quality = {comp: clean_by_comp[comp] / total for comp, total in total_by_comp.items() if total}
    cutoffs = earliest_existing_year(data_root)

    groups: dict[tuple, list[dict]] = defaultdict(list)
    skipped = Counter()
    for row in source_rows:
        comp = country_key(row.get("competition"))
        ratio = quality.get(comp, 0.0)
        record, reason = normalize_row(row, cutoff_years=cutoffs, quality_ratio=ratio)
        if reason:
            skipped[reason] += 1
            continue
        groups[(record["competition_code"], record["date"], record["home_team"], record["away_team"])].append(record)

    kept, duplicates, conflicts = [], 0, 0
    for versions in groups.values():
        if len(versions) > 1:
            duplicates += len(versions) - 1
            scores = {(v["full_time_home_goals"], v["full_time_away_goals"]) for v in versions}
            if len(scores) > 1:
                conflicts += 1
                continue
        kept.append(versions[0])
    kept.sort(key=lambda r: (r["country"], r["date"], r["home_team"], r["away_team"]))

    out = destination / "normalized"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.jsonl.gz"):
        old.unlink()
    by_comp: dict[str, list[dict]] = defaultdict(list)
    for row in kept:
        slug = country_key(row["source_competition"])
        by_comp[slug].append(row)

    file_entries = []
    for slug, records in sorted(by_comp.items()):
        records.sort(key=lambda r: (r["date"], r["home_team"], r["away_team"]))
        rel = f"normalized/{slug}.jsonl.gz"
        with gzip.open(destination / rel, "wt", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        file_entries.append({
            "country": country_label(slug), "competition_code": "SC-" + slug.upper(),
            "source_competition": slug, "continent": records[0]["source_continent"], "matches": len(records),
            "first_date": records[0]["date"], "last_date": records[-1]["date"],
            "country_match_ratio": round(quality.get(slug, 0.0), 5),
            "source_cutoff_year": cutoffs.get(slug), "normalized_path": rel,
        })

    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    excluded_competitions = [
        {"source_competition": comp, "source_rows": total, "country_match_ratio": round(quality.get(comp, 0.0), 5),
         "reason": "mapping_competition_trop_incoherent"}
        for comp, total in sorted(total_by_comp.items())
        if quality.get(comp, 0.0) < MIN_COUNTRY_MATCH_RATIO
    ]
    manifest = {
        "schema_version": 1, "source": SOURCE_REPO, "source_commit": SOURCE_COMMIT,
        "source_url": SOURCE_URL, "license": LICENSE,
        "license_url": "https://opendatacommons.org/licenses/by/1-0/",
        "attribution": ATTRIBUTION, "source_parquet_sha256": source_hash,
        "filters": {
            "level": "national", "continents": ["Africa", "Asia"],
            "full_time": "F (90 minutes only)", "minimum_date": MIN_DATE.isoformat(),
            "country_match_ratio_minimum": MIN_COUNTRY_MATCH_RATIO,
            "home_and_away_country_must_match_competition": True,
            "overlap_policy": "import only dates before the earliest existing Football-Data/OpenFootball season for that country",
            "no_odds_or_half_time_scores": True,
        },
        "imported_period": {
            "first_date": min((r["date"] for r in kept), default=None),
            "last_date": max((r["date"] for r in kept), default=None),
        },
        "totals": {
            "source_rows_africa_asia_national": len(source_rows),
            "imported_matches": len(kept), "competitions_imported": len(file_entries),
            "duplicates_removed": duplicates, "conflicting_groups_excluded": conflicts,
            "skipped_by_reason": dict(skipped),
        },
        "existing_archive_cutoff_years": cutoffs,
        "excluded_competitions": excluded_competitions,
        "competitions": file_entries,
    }
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "import_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest["totals"], ensure_ascii=False))
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="data/schochastics/games.parquet")
    parser.add_argument("--destination", default="data/schochastics")
    parser.add_argument("--data-root", default="data")
    args = parser.parse_args()
    result = import_parquet(Path(args.source), Path(args.destination), Path(args.data_root))
    if result["totals"]["imported_matches"] == 0:
        raise SystemExit("Aucun résultat historique vérifié à importer")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
