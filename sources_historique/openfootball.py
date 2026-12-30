#!/usr/bin/env python3
"""Importe les résultats OpenFootball CC0 (Afrique/Asie) sans toucher aux archives Football-Data."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

REPO = "openfootball/world"
MONTHS = {m: i for i, m in enumerate(("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(), 1)}
SCORE = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)\s*-\s*(\d+)(?:\s+\((\d+)\s*-\s*(\d+)\))?(?:\s+\[(awarded)\])?\s*$")
DATE_WORD = re.compile(r"^\s*(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
DATE_NUM = re.compile(r"^\s*(\d{1,2})\.(\d{1,2})\.\s*$")
TITLE = re.compile(r"^=\s*([^|]+?)\s*\|\s*(.+?)\s*$")
DECLARED = re.compile(r"^#\s*Matches\s+(\d+)\s*$", re.M)
DATE_RANGE = re.compile(r"^#\s*Date\s+(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*-\s*(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?", re.M)


def _season_year(path: str) -> int:
    m = re.search(r"/(\d{4})(?:-\d{2,4})?_", path)
    if not m:
        raise ValueError(f"Saison non identifiable: {path}")
    return int(m.group(1))


def _parse_date_heading(line: str, year: int) -> date | None:
    m = DATE_WORD.match(line)
    if m:
        month = MONTHS.get(m.group(1))
        if not month:
            return None
        try:
            return date(int(m.group(3) or year), month, int(m.group(2)))
        except ValueError:
            return date.min
    m = DATE_NUM.match(line)
    if m:
        try:
            return date(year, int(m.group(2)), int(m.group(1)))
        except ValueError:
            return date.min
    return None



def _declared_date_range(content: str, season_year: int) -> tuple[date | None, date | None]:
    match = DATE_RANGE.search(content)
    if not match:
        return None, None
    start_month, start_day = MONTHS.get(match.group(1)), int(match.group(2))
    end_month, end_day = MONTHS.get(match.group(4)), int(match.group(5))
    if not start_month or not end_month:
        return None, None
    start_year = int(match.group(3)) if match.group(3) else None
    end_year = int(match.group(6)) if match.group(6) else None
    if start_year is None and end_year is None:
        start_year = season_year
        end_year = season_year + (1 if end_month < start_month else 0)
    elif start_year is None:
        start_year = end_year - (1 if start_month > end_month else 0)
    elif end_year is None:
        end_year = start_year + (1 if end_month < start_month else 0)
    try:
        return date(start_year, start_month, start_day), date(end_year, end_month, end_day)
    except ValueError:
        return None, None


def parse_file(content: str, path: str, commit: str) -> tuple[list[dict], dict]:
    season_year = _season_year(path)
    year = season_year
    range_start, range_end = _declared_date_range(content, season_year)
    current: date | None = None
    previous_month: int | None = None
    country = path.split("/")[1].replace("-", " ").title()
    competition = Path(path).stem
    for line in content.splitlines():
        mt = TITLE.match(line.strip())
        if mt:
            country, competition = mt.group(1).strip(), mt.group(2).strip()
            break
    declared_match = DECLARED.search(content)
    declared = int(declared_match.group(1)) if declared_match else None
    rows, invalid, invalid_dates, undated, out_of_range = [], 0, 0, 0, 0
    current_explicit_year = False
    for line in content.splitlines():
        no_date = re.match(r"^\s*#\s*No date\s+(.+)$", line)
        if no_date and SCORE.match(no_date.group(1)):
            undated += 1
            continue
        candidate = _parse_date_heading(line, year)
        if candidate == date.min:
            current = None
            invalid_dates += 1
            continue
        if candidate:
            word_date = DATE_WORD.match(line)
            current_explicit_year = bool(word_date and word_date.group(3))
            if current and candidate.year == year and previous_month and candidate.month < previous_month - 6:
                candidate = date(year + 1, candidate.month, candidate.day)
            current = candidate
            year = candidate.year
            previous_month = candidate.month
            continue
        m = SCORE.match(line)
        if not m:
            continue
        if current is None:
            invalid += 1
            continue
        home, away = m.group(1).strip(), m.group(2).strip()
        if not home or not away:
            invalid += 1
            continue
        hg, ag = int(m.group(3)), int(m.group(4))
        ht_h, ht_a = (int(m.group(5)), int(m.group(6))) if m.group(5) is not None else (None, None)
        if ht_h is not None and (ht_h > hg or ht_a > ag):
            invalid += 1
            continue
        if range_start and range_end:
            date_status = "WITHIN_DECLARED_RANGE" if range_start <= current <= range_end else "OUTSIDE_DECLARED_RANGE"
        else:
            date_status = "EXPLICIT_YEAR" if current_explicit_year else "INFERRED_NO_RANGE"
        if date_status == "OUTSIDE_DECLARED_RANGE":
            out_of_range += 1
        rows.append({
            "date": current.isoformat(), "source_date_status": date_status,
            "country": country, "competition": competition,
            "competition_code": "OF-" + path.split("/")[1].upper() + "-" + Path(path).stem.rsplit("_", 1)[-1].upper(),
            "season": Path(path).stem.split("_", 1)[0], "home_team": home, "away_team": away,
            "full_time_home_goals": hg, "full_time_away_goals": ag,
            "half_time_home_goals": ht_h, "half_time_away_goals": ht_a,
            "result_status": "awarded" if m.group(7) else "played",
            "source": REPO, "source_path": path,
            "source_url": f"https://github.com/{REPO}/blob/{commit}/{path}",
        })
    return rows, {
        "declared_matches": declared, "parsed_matches": len(rows),
        "unparsed_score_lines": invalid, "undated_results": undated,
        "invalid_date_headings": invalid_dates, "out_of_range_matches": out_of_range,
        "date_range_start": range_start.isoformat() if range_start else None,
        "date_range_end": range_end.isoformat() if range_end else None,
        "country": country, "competition": competition,
    }


def discover_files(source_root: Path) -> tuple[str, list[str]]:
    subprocess.run(
        ["git", "clone", "--depth", "1", "https://github.com/openfootball/world.git", str(source_root)],
        check=True, capture_output=True, text=True,
    )
    commit = subprocess.check_output(
        ["git", "-C", str(source_root), "rev-parse", "HEAD"], text=True
    ).strip()
    selected = []
    for region in ("africa", "asia"):
        for file in sorted((source_root / region).glob("*/*.txt")):
            path = file.relative_to(source_root).as_posix()
            parts = path.split("/")
            if len(parts) != 3:
                continue
            if parts[1] in {"champions-league", "african-football-league"}:
                continue
            try:
                season = _season_year(path)
            except ValueError:
                continue
            # Chine/Japon : ne pas dupliquer les saisons déjà présentes dans Football-Data.
            if parts[1] == "china" and season > 2020:
                continue
            if parts[1] == "japan" and season > 2020:
                continue
            selected.append(path)
    return commit, sorted(selected)


def _import_files(destination: Path, source_root: Path, commit: str, paths: list[str]) -> dict:
    normalized = destination / "normalized"
    raw_root = destination / "raw"
    entries, totals = [], Counter()
    for path in paths:
        raw = (source_root / path).read_bytes()
        text = raw.decode("utf-8-sig", errors="replace")
        rows, stats = parse_file(text, path, commit)
        declared = stats["declared_matches"]
        parsed = stats["parsed_matches"]
        coverage_status = "COMPLETE" if declared is not None and parsed == declared else ("PARTIAL" if declared is not None else "NOT_MEASURED")
        stats["awarded_matches"] = sum(1 for row in rows if row.get("result_status") == "awarded")
        for row in rows:
            row["source_coverage_status"] = coverage_status
        rel = Path(path)
        raw_path = raw_root / rel
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(raw)
        out = normalized / rel.parts[1] / (rel.stem + ".jsonl")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
        entry = {
            "source_path": path, "source_url": f"https://github.com/{REPO}/blob/{commit}/{path}",
            "raw_sha256": hashlib.sha256(raw).hexdigest(), "raw_bytes": len(raw),
            "normalized_path": str(out.relative_to(destination)),
            "coverage_ratio": round(parsed / declared, 4) if declared else None,
            "coverage_status": coverage_status,
            **stats,
        }
        entries.append(entry)
        totals["files"] += 1
        totals["matches"] += len(rows)
        totals["unparsed_score_lines"] += stats["unparsed_score_lines"]
        totals["undated_results"] += stats["undated_results"]
        totals["awarded_matches"] += stats["awarded_matches"]
        totals["out_of_range_matches"] += stats["out_of_range_matches"]
        totals["inferred_no_range_matches"] += sum(1 for row in rows if row["source_date_status"] == "INFERRED_NO_RANGE")
        totals["backtest_eligible_matches"] += sum(1 for row in rows if row["source_date_status"] in {"WITHIN_DECLARED_RANGE", "EXPLICIT_YEAR"})
        totals["goal_backtest_eligible_matches"] += sum(1 for row in rows if row["source_date_status"] in {"WITHIN_DECLARED_RANGE", "EXPLICIT_YEAR"} and row.get("result_status") != "awarded")
        totals["date_unverified_matches"] += sum(1 for row in rows if row["source_date_status"] not in {"WITHIN_DECLARED_RANGE", "EXPLICIT_YEAR"})
    manifest = {
        "schema_version": 1, "source": REPO, "source_commit": commit,
        "license": "CC0-1.0 (source repository)", "license_url": f"https://github.com/{REPO}/blob/{commit}/LICENSE.md",
        "generated_for": "ARCHETYPE Foot", "totals": dict(totals), "files": entries,
    }
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def import_all(destination: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="archetype-openfootball-") as temp:
        source_root = Path(temp) / "world"
        commit, paths = discover_files(source_root)
        return _import_files(destination, source_root, commit, paths)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", default="data/openfootball")
    args = parser.parse_args()
    manifest = import_all(Path(args.destination))
    print(json.dumps(manifest["totals"], ensure_ascii=False))
    if manifest["totals"]["matches"] == 0:
        raise SystemExit("Aucun résultat importé")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
