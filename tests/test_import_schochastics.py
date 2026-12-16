from datetime import date

from sources_historique.import_schochastics import country_key, normalize_row


def _row(**updates):
    row = {
        "date": date(2010, 5, 2), "home": "Coton Sport", "away": "Canon Yaoundé",
        "gh": 2, "ga": 1, "competition": "cameroon",
        "home_country": "cameroon", "away_country": "cameroon",
        "continent": "Africa", "level": "national", "full_time": "F",
    }
    row.update(updates)
    return row


def test_aliases_pays_sont_normalises():
    assert country_key("Côte d'Ivoire") == "cote-divoire"
    assert country_key("Cabo Verde") == "cape-verde-islands"
    assert country_key("China") == "china-pr"


def test_importe_un_resultat_national_90_minutes():
    record, reason = normalize_row(_row(), cutoff_years={}, quality_ratio=1.0)
    assert reason is None
    assert record["country"] == "Cameroon"
    assert record["full_time_home_goals"] == 2
    assert record["half_time_home_goals"] is None
    assert record["source_date_status"] == "EXPLICIT_DATE"
    assert record["source_coverage_status"] == "NOT_MEASURED"
    assert record["calendar_year"] == 2010
    assert "season" not in record


def test_rejette_mismatch_pays_equipes():
    record, reason = normalize_row(_row(away_country="nigeria"), cutoff_years={}, quality_ratio=1.0)
    assert record is None
    assert reason == "pays_equipes_incoherent"


def test_rejette_competition_a_mapping_trop_incoherent():
    record, reason = normalize_row(_row(competition="chad"), cutoff_years={}, quality_ratio=0.078)
    assert record is None
    assert reason == "mapping_competition_trop_incoherent"


def test_rejette_extra_time_et_donnees_avant_2000():
    record, reason = normalize_row(_row(full_time="E"), cutoff_years={}, quality_ratio=1.0)
    assert record is None
    assert reason == "pas_90_minutes"
    record, reason = normalize_row(_row(date=date(1999, 12, 31)), cutoff_years={}, quality_ratio=1.0)
    assert record is None
    assert reason == "avant_2000"


def test_rejette_chevauchement_archive_existante():
    record, reason = normalize_row(_row(date=date(2022, 1, 1)), cutoff_years={"cameroon": 2022}, quality_ratio=1.0)
    assert record is None
    assert reason == "chevauchement_archive_existante"


def test_rejette_niveau_et_continent_hors_perimetre():
    record, reason = normalize_row(_row(level="cup"), cutoff_years={}, quality_ratio=1.0)
    assert record is None
    assert reason == "niveau_non_national"
    record, reason = normalize_row(_row(continent="Europe"), cutoff_years={}, quality_ratio=1.0)
    assert record is None
    assert reason == "continent_non_cible"
