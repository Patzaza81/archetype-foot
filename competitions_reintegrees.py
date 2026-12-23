#!/usr/bin/env python3
"""Coupes et deuxièmes divisions remises dans l'analyse (Patrick, 23/12/2026 : « J'ai besoin que les matchs de coupe soit analysé
et tous les deuxième division de championnat qu'on avait retirés »). Remplace, pour ces compétitions seulement, le tri du 03/09/2026
de precalcul.py. Restent hors champ : jeunes, réserves, femmes hors liste, sélections nationales, amicaux, divisions 3 et plus.

Coupe : une équipe n'y joue que quelques matchs. Son historique est donc lu dans son CHAMPIONNAT de la saison (choisit_championnat),
jamais complété par une autre saison. Les noms sont ceux de Matchendirect, relevés dans le dépôt de septembre à décembre 2026."""
import re

DEUXIEMES_DIVISIONS = {
    "ARY Macédoine": ("Division 2",), "Afrique du Sud": ("Ligue 1",), "Albanie": ("Ligue 1",), "Algérie": ("Ligue 2",),
    "Andorre": ("2ème Division",), "Arménie": ("1. Ligue",), "Autriche": ("Ligue 2",), "Bahreïn": ("2e Division",),
    "Bosnie-Herzégovine": ("1. Ligue",), "Brésil": ("Série B",), "Bulgarie": ("Vtora Liga",), "Bélarus": ("1ère Division",),
    "Chili": ("Primera B",), "Chine": ("Ligue 1",), "Chypre": ("2ème Division",), "Colombie": ("Première B",),
    "Corée du Sud": ("K-Ligue 2",), "Costa Rica": ("Liga de Ascenso",), "Croatie": ("Prva NL",), "Danemark": ("1ère Division",),
    "Estonie": ("Esiliiga A",), "Etats-Unis": ("USL",), "Ghana": ("Division Une",), "Grèce": ("Super Ligue 2",),
    "Guatemala": ("1ère Division",), "Géorgie": ("Erovnuli Ligue 2", "Erovnuli Liga 2"), "Hong Kong": ("HKFA 1ère Division",),
    "Indonésie": ("Divisi Utama",), "Iran": ("Division 1",), "Iraq": ("Premier League",), "Irlande": ("Division 1",),
    "Irlande du Nord": ("Championnat",), "Islande": ("1 Deild Karla",), "Israël": ("Leumit Ligue",), "Japon": ("J2 Ligue",), "Jordanie": ("1. Division",),
    "Koweït": ("Division 1",), "Lituanie": ("1 Ligue", "1 Lyga"), "Luxembourg": ("Promotion D'Honneur",), "Mexique": ("Ascenso MX",),
    "Monténégro": ("Druga Liga",), "Oman": ("Ligue de Première Division",), "Ouganda": ("Big Ligue",), "Ouzbékistan": ("1ère Division",),
    "Panama": ("Liga Prom",), "Paraguay": ("Division Intermedia",), "Pays de Galles": ("Feeder Ligues",), "Pérou": ("2. Ligue",),
    "Qatar": ("Division 2",), "Roumanie": ("Ligue 2",), "Russie": ("FNL",), "République Tchèque": ("2ème Ligue",),
    "Serbie": ("Prva Liga",), "Slovaquie": ("2. Liga",), "Tanzanie": ("1. Ligue",), "Thaïlande": ("2. Ligue",), "Tunisie": ("Ligue 2",),
    "Uruguay": ("Segunda Division",), "Venezuela": ("Segunda Division",), "Viêt-Nam": ("Première Division",), "ÉAU": ("Division 1",),
    "Écosse": ("Première Division",), "Égypte": ("2. Ligue",), "Équateur": ("Première B",), "Îles Féroé": ("1 Deild",),
}
DIVISIONS_INFERIEURES = {"Etats-Unis": ("USL Ligue 1",)}       # même début de nom, mais 3e échelon

# Zones : seulement les coupes de CLUBS (les sélections nationales n'ont pas de championnat à lire).
ZONES = {"Europe", "Afrique", "Asie", "Amérique du Nord", "Amérique du Sud", "Monde", "Océanie"}
_COUPES_DE_CLUBS = re.compile(r"ligue des champions|champions league|ligue europa|ligue conf[eé]rence|conf[eé]d[eé]ration caf|super coupe d|libertadores"
                              r"|sudamericana|recopa|afc challenge|championnat des clubs|championnat du monde des clubs|coupe des clubs"
                              r"|coupe d'am[eé]rique centrale|coupe des ligues|campeones cup|coupe des champions\b|supercoupe", re.I)
_MOT_COUPE = re.compile(r"\b(super ?)?(coupes?|cup|copa|coppa|beker|pokal|troph[eé]e|trophy|shield|bouclier)\b|championnat canadien", re.I)
_HORS_CHAMP = re.compile(r"femm|f[eé]min|femenin|zensk|frauen|women|dames|wsl|\bwe\b|imp[eé]ratrice|championnes|[- ]?\b[uk] ?-?\d\d\b|\b\d\d ans|jeunes|junior|juvenil|r[eé]serve|amica", re.I)
# Championnats dont une phase porte un mot de coupe (« MLS Cup », « Copa Sudamericana Play-off ») : ce sont des championnats.
_CHAMPIONNATS_NOMMES_COUPE = (("Argentine", "Copa de la Liga Profesional"), ("Etats-Unis", "MLS"), ("Équateur", "Première A"))


def _decoupe(nom):
    c = " ".join(str(nom or "").split())
    pays, sep, comp = c.partition(":")
    return (pays.strip(), comp.strip()) if sep else ("", "")


def _commence(comp, prefixe):
    return re.match(re.escape(prefixe) + r"(?!\w)", comp, re.I) is not None


def est_coupe(nom):
    """Coupe de clubs (nationale, de la ligue, super coupe, continentale), hommes seulement."""
    pays, comp = _decoupe(nom)
    if not comp or _HORS_CHAMP.search(comp) or any(pays == p and _commence(comp, c) for p, c in _CHAMPIONNATS_NOMMES_COUPE):
        return False
    return bool((_COUPES_DE_CLUBS if pays in ZONES else _MOT_COUPE).search(comp))


def est_deuxieme_division(nom):
    pays, comp = _decoupe(nom)
    if not comp or _HORS_CHAMP.search(comp) or _MOT_COUPE.search(comp): return False
    if any(_commence(comp, p) for p in DIVISIONS_INFERIEURES.get(pays, ())): return False
    return any(_commence(comp, p) for p in DEUXIEMES_DIVISIONS.get(pays, ()))


def est_reintegree(nom):
    return est_coupe(nom) or est_deuxieme_division(nom)


def historique_a_lire_en_championnat(nom):
    """Coupes dont l'historique vient du championnat. Les phases de ligue européennes gardent leur lecture d'origine."""
    pays, comp = _decoupe(nom)
    return est_coupe(nom) and not (pays == "Europe" and "Phase de Ligue" in comp)


def choisit_championnat(sections):
    """sections = [(titre complet « Pays : Compétition », nombre de matchs joués)]. Championnat de la saison = la section qui n'est ni coupe,
    ni compétition de zone, ni hors champ, et qui compte le plus de matchs joués. Aucune = None (équipe refusée, rien d'inventé)."""
    L = [(n, -i, t) for i, (t, n) in enumerate(sections)
         if n and _decoupe(t)[1] and _decoupe(t)[0] not in ZONES and not est_coupe(t) and not _HORS_CHAMP.search(_decoupe(t)[1])]
    return max(L)[2] if L else None
