"""Vérifie que les archives ouvertes importées sont réellement lues par la matrice."""
from __future__ import annotations

import json
from pathlib import Path

from matrice_scenarios.football_data import load_football_data


def main() -> int:
    records, diagnostic = load_football_data(root="data/football_data")
    open_manifest = json.loads(Path("data/openfootball/manifest.json").read_text(encoding="utf-8"))
    sch_manifest = json.loads(Path("data/schochastics/import_manifest.json").read_text(encoding="utf-8"))
    sources = diagnostic.get("sources", {})
    expected_open = open_manifest["totals"]["goal_backtest_eligible_matches"]
    expected_sch = sch_manifest["totals"]["imported_matches"]
    loaded_open = sources.get("openfootball", 0)
    loaded_sch = sources.get("schochastics", 0)
    assert 0 < loaded_open <= expected_open, (loaded_open, expected_open)
    assert loaded_sch == expected_sch, (loaded_sch, expected_sch)
    assert all(not row["target_odds"] for row in records if row["source_archive"] in {"openfootball", "schochastics"})
    report = {
        "matrix_loaded_matches": diagnostic["matches"],
        "sources_loaded": sources,
        "openfootball_expected_goal_backtest_eligible": expected_open,
        "openfootball_awarded_excluded": open_manifest["totals"].get("awarded_matches", 0),
        "openfootball_not_loaded_after_matrix_dedup": expected_open - loaded_open,
        "schochastics_expected_imported": expected_sch,
        "schochastics_not_loaded": expected_sch - loaded_sch,
        "leagues_loaded": diagnostic["leagues"],
        "first_date": diagnostic["first_date"], "last_date": diagnostic["last_date"],
        "rejected": diagnostic["rejected"],
        "open_archives_have_no_odds": True,
        "prematch_proof": diagnostic["prematch_proof"],
    }
    Path("data/schochastics/matrix_integration_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
