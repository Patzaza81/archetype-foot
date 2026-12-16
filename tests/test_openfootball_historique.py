from datetime import date
from sources_historique.openfootball import parse_file


def test_parse_dates_explicites_et_scores_mi_temps():
    raw = """= Egypt | Premiership 2024/25
# Matches    2
▪ Matchday 1
  Wed Oct 30 2024
    Haras El Hodood         v Smouha Sporting Club     1-3 (1-2)
  Thu Nov 7
    ZED FC                  v Al Ahly SC               0-1 (0-1)
"""
    rows, stats = parse_file(raw, "africa/egypt/2024-25_eg1.txt", "abc123")
    assert len(rows) == 2
    assert rows[0]["date"] == "2024-10-30"
    assert rows[0]["half_time_home_goals"] == 1
    assert rows[1]["date"] == "2024-11-07"
    assert stats["unparsed_score_lines"] == 0


def test_parse_date_numerique_sans_annee():
    raw = """= Nigeria | Premier League 2024/25
# Matches 1
  08.09.
    16:00  Abia Warriors FC v Remo Stars FC 2-0 (1-0)
"""
    rows, _ = parse_file(raw, "africa/nigeria/2024-25_ng1.txt", "abc123")
    assert rows[0]["date"] == "2024-09-08"


def test_rejet_mi_temps_incoherent():
    raw = """= Test | League 2024
  Sat Sep 7 2024
    Team A v Team B 1-0 (2-0)
"""
    rows, stats = parse_file(raw, "asia/kazakhstan/2024_kz1.txt", "abc123")
    assert rows == []
    assert stats["unparsed_score_lines"] == 1


def test_date_calendaire_invalide_ne_propage_pas_la_date_precedente():
    raw = """= Test | League 2024
  Sat Sep 7 2024
    Team A v Team B 1-0
  31.04.
    Team C v Team D 2-0
"""
    rows, stats = parse_file(raw, "asia/kazakhstan/2024_kz1.txt", "abc123")
    assert len(rows) == 1
    assert rows[0]["date"] == "2024-09-07"
    assert stats["invalid_date_headings"] == 1
    assert stats["unparsed_score_lines"] == 1


def test_parse_score_officiel_attribue():
    raw = """= Ghana | Premier League 2024/25
  Sun May 18 2025
    Dreams FC v Nsoatreman FC 3-0 [awarded]
"""
    rows, _ = parse_file(raw, "africa/ghana/2024-25_gh1.txt", "abc123")
    assert len(rows) == 1
    assert rows[0]["full_time_home_goals"] == 3
    assert rows[0]["result_status"] == "awarded"
    assert rows[0]["half_time_home_goals"] is None


def test_result_sans_date_exclu_et_comptabilise():
    raw = """= Egypt | Premier League 2001/02
# No date    Team A v Team B 2-1
"""
    rows, stats = parse_file(raw, "africa/egypt/2001-02_eg1.txt", "abc123")
    assert rows == []
    assert stats["undated_results"] == 1
    assert stats["unparsed_score_lines"] == 0

def test_dates_hors_plage_declaree_ne_sont_pas_fiabilisees():
    raw = """= Nigeria | Premier League 2023/24
# Date Fri Jan 06 2023 - Thu Dec 28 2023 (356d)
  02.10.
    Team A v Team B 1-0
  10.01.
    Team C v Team D 2-0
"""
    rows, stats = parse_file(raw, "africa/nigeria/2023-24_ng1.txt", "abc123")
    assert rows[0]["source_date_status"] == "WITHIN_DECLARED_RANGE"
    assert rows[1]["source_date_status"] == "OUTSIDE_DECLARED_RANGE"
    assert stats["out_of_range_matches"] == 1
