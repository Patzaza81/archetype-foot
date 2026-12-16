import json

from matrice_scenarios.football_data import load_football_data


def test_openfootball_est_integre_a_la_matrice_sans_cotes_et_sans_scores_attribues(tmp_path):
    data = tmp_path / "data"
    out = data / "openfootball/normalized/ghana/2024-25_gh1.jsonl"
    out.parent.mkdir(parents=True)
    played = {
        "date": "2024-09-08", "country": "Ghana", "competition": "Premier League",
        "competition_code": "OF-GHANA-GH1", "home_team": "Team A", "away_team": "Team B",
        "full_time_home_goals": 2, "full_time_away_goals": 0,
        "half_time_home_goals": 1, "half_time_away_goals": 0,
        "result_status": "played",
        "source": "openfootball", "source_path": "africa/ghana/2024-25_gh1.txt",
        "source_coverage_status": "COMPLETE", "source_date_status": "WITHIN_DECLARED_RANGE",
        "source_url": "https://github.com/openfootball/world/blob/abc/africa/ghana/2024-25_gh1.txt",
    }
    awarded = dict(
        played, date="2024-09-09", home_team="Team C", away_team="Team D",
        result_status="awarded", full_time_home_goals=3, full_time_away_goals=0,
        half_time_home_goals=None, half_time_away_goals=None,
    )
    out.write_text("\n".join(json.dumps(row) for row in (played, awarded)) + "\n", encoding="utf-8")

    records, diagnostic = load_football_data(root=data / "football_data")
    assert len(records) == 1
    assert records[0]["league"] == "Ghana : Premier League"
    assert records[0]["home_goals"] == 2
    assert records[0]["half_time_home_goals"] == 1
    assert records[0]["half_time_away_goals"] == 0
    assert records[0]["target_odds"] == {}
    assert records[0]["source_archive"] == "openfootball"
    assert records[0]["source_coverage_status"] == "COMPLETE"
    assert diagnostic["sources"] == {"openfootball": 1}
    assert diagnostic["rejected"]["OPENFOOTBALL_RESULT_AWARDED_EXCLUDED"] == 1
