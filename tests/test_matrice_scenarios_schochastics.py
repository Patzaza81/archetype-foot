import gzip
import json

from matrice_scenarios.football_data import load_football_data


def test_schochastics_est_charge_sans_cotes(tmp_path):
    data = tmp_path / "data"
    path = data / "schochastics/normalized/cameroon.jsonl.gz"
    path.parent.mkdir(parents=True)
    row = {
        "date": "2010-05-02", "country": "Cameroon", "competition": "Top-tier national league",
        "competition_code": "SC-CAMEROON", "home_team": "Coton Sport", "away_team": "Canon Yaoundé",
        "full_time_home_goals": 2, "full_time_away_goals": 1,
        "source": "schochastics/football-data", "source_path": "data/results/games.parquet",
        "source_url": "https://github.com/schochastics/football-data/blob/abc/data/results/games.parquet",
        "source_license": "ODC-BY-1.0", "source_attribution": "Dataset by schochastics.",
        "source_date_status": "EXPLICIT_DATE", "source_coverage_status": "NOT_MEASURED",
        "source_mapping_status": "COUNTRY_MATCH_GE_95", "result_status": "played",
    }
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")

    records, diagnostic = load_football_data(root=data / "football_data")
    assert len(records) == 1
    assert records[0]["source_archive"] == "schochastics"
    assert records[0]["country"] == "Cameroon"
    assert records[0]["target_odds"] == {}
    assert records[0]["half_time_home_goals"] is None
    assert diagnostic["sources"]["schochastics"] == 1
