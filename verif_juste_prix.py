"""Onglet « −3,5 buts » d'Analyse Verdict (Patrick, 12/12/2026) : juste prix du « moins de 3,5 buts ».

Le match n'est montré que si la cote BetPawa du moins de 3,5 buts est AU-DESSUS de son juste prix, et cotée 1,26 ou plus (cote minimale de la page).
Juste prix = probabilité du moins de 3,5 déduite des cotes de la bourse Betfair publiées par Football-Data (fichier des matchs à venir, fixtures.csv) :
ligne plus / moins de 2,5 buts et 1X2, sans marge, passées dans le modèle figé de data/verif_pronostics/juste_prix_moins35.json
(calibré sur les matchs joués de 2005-06 à 2025-26 : etudes/juste_prix_moins35_2026_12/calibrer.py).
Seuls les championnats couverts par Football-Data (et reliés par data/correspondances/equipes.json) peuvent avoir un juste prix.

Registre en ajout seulement (empreintes chaînées) : data/verif_pronostics/juste_prix_moins35.jsonl, une ligne par match et par relevé, écrite
seulement AVANT le coup d'envoi et seulement quand le juste prix change. La page lit le dernier relevé avant le coup d'envoi.
Mode mesure : aucun autre onglet, moteur ni ticket ne lit ce juste prix. Étude : etudes/juste_prix_moins35_2026_12/etude_archive.py."""
import csv, datetime, hashlib, io, json, math, os, urllib.request

RACINE = os.path.dirname(os.path.abspath(__file__))
DOSSIER = os.path.join(RACINE, "data", "verif_pronostics")
PARAMS = os.path.join(DOSSIER, "juste_prix_moins35.json")
REGISTRE = os.path.join(DOSSIER, "juste_prix_moins35.jsonl")
CORRESPONDANCES = os.path.join(RACINE, "data", "correspondances", "equipes.json")
URL_FIXTURES = "https://www.football-data.co.uk/fixtures.csv"
MARCHE = "total_moins_3.5"
SOURCE = "Betfair (bourse), Football-Data"
COLONNES = {"moins25": "BFE<2.5", "plus25": "BFE>2.5", "1": "BFEH", "N": "BFED", "2": "BFEA"}


def nombre(x):
    try:
        v = float(x)
        return v if v > 1.0 else None
    except (TypeError, ValueError):
        return None


def variables(moins25, plus25, c1, cn, c2):
    """Variables du modèle à partir des cotes (avec marge) : l = logit(P moins de 2,5), e = |P(1) - P(2)|, probabilités sans marge. None si une cote manque."""
    if not all((moins25, plus25, c1, cn, c2)): return None
    pu = (1 / moins25) / (1 / moins25 + 1 / plus25); s = 1 / c1 + 1 / cn + 1 / c2
    if not 0 < pu < 1: return None
    l = math.log(pu / (1 - pu)); e = abs(1 / c1 / s - 1 / c2 / s)
    return [l, l * l, e, e * e, l * e]


def charger(chemin=None):
    try: P = json.load(open(chemin or PARAMS, encoding="utf-8"))
    except (OSError, ValueError): return None
    return P if (P.get("modele") or {}).get("coefficients") else None


def probabilite(cotes, P):
    """P(moins de 3,5) d'après les cotes de référence {moins25, plus25, 1, N, 2}. None si une cote manque."""
    x = variables(*(cotes.get(k) for k in ("moins25", "plus25", "1", "N", "2")))
    if x is None: return None
    b = P["modele"]["coefficients"]; z = b[0] + sum(bi * xi for bi, xi in zip(b[1:], x))
    return 1 / (1 + math.exp(-z))


def _date(s):
    try:
        j, m, a = (s or "").strip().split("/"); a = int(a); a = a + 2000 if a < 100 else a
        return datetime.date(a, int(m), int(j))
    except (ValueError, TypeError):
        return None


def lire_fixtures(texte):
    """Lignes du fichier des matchs à venir de Football-Data -> [{div, date, domicile_fd, exterieur_fd, cotes}] (cotes Betfair complètes seulement)."""
    out = []
    texte = texte.lstrip("\ufeff").removeprefix("\u00ef\u00bb\u00bf")      # marque BOM du fichier, lu en UTF-8 ou en latin-1
    for r in csv.DictReader(io.StringIO(texte)):
        cotes = {k: nombre(r.get(c)) for k, c in COLONNES.items()}; j = _date(r.get("Date"))
        if j and r.get("HomeTeam") and r.get("AwayTeam") and all(cotes.values()):
            out.append({"div": (r.get("Div") or "").strip(), "date": j.isoformat(), "heure_uk": (r.get("Time") or "").strip(), "domicile_fd": r["HomeTeam"].strip(), "exterieur_fd": r["AwayTeam"].strip(), "cotes": cotes})
    return out


def telecharger(url=URL_FIXTURES, timeout=60):
    """Texte du fichier des matchs à venir, ou None (réseau indisponible : la page garde les relevés déjà enregistrés)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "archetype-foot"})
        return urllib.request.urlopen(req, timeout=timeout).read().decode("latin-1")
    except Exception:
        return None


def index_fixtures(fixtures, corr):
    """{(date, domicile matchendirect, extérieur matchendirect): fixture} ; une équipe que la correspondance ne relie pas est ignorée ; deux fixtures sur la même clé = doute, clé retirée."""
    I, doute = {}, set()
    for f in fixtures:
        eq = ((corr.get("divisions") or {}).get(f["div"]) or {}).get("equipes") or {}
        h, a = (eq.get(f["domicile_fd"]) or {}).get("matchendirect"), (eq.get(f["exterieur_fd"]) or {}).get("matchendirect")
        if not (h and a): continue
        k = (f["date"], h, a)
        if k in I: doute.add(k)
        I[k] = f
    for k in doute: I.pop(k, None)
    return I


def relier(x, I):
    """Fixture du match x de l'archive : mêmes équipes, même jour à un jour près (heure anglaise contre jour du match) ; None sinon."""
    try: j = datetime.date.fromisoformat(x["date"])
    except (KeyError, TypeError, ValueError): return None
    for k in (0, -1, 1):
        f = I.get(((j + datetime.timedelta(days=k)).isoformat(), x.get("domicile"), x.get("exterieur")))
        if f: return f
    return None


def _empreinte(prec, rec):
    return hashlib.sha256((prec + json.dumps(rec, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()


def lire_registre(chemin=None):
    chemin = chemin or REGISTRE
    if not os.path.exists(chemin): return []
    return [json.loads(l) for l in open(chemin, encoding="utf-8") if l.strip()]


def verifier_registre(chemin=None):
    """Liste des anomalies (ligne modifiée, supprimée ou insérée après coup) ; [] si le registre est intact."""
    prec, anom = "", []
    for i, r in enumerate(lire_registre(chemin)):
        e = r.get("empreinte"); rec = {k: v for k, v in r.items() if k != "empreinte"}
        if _empreinte(prec, rec) != e: anom.append(i)
        prec = e or ""
    return anom


def actualiser(matchs, maintenant, texte=None, P=None, corr=None, chemin=None):
    """Ajoute au registre le juste prix des matchs À VENIR (coup d'envoi après maintenant) reliés au fichier de Football-Data, seulement s'il a changé.
    matchs : fiches de l'archive (domicile, exterieur, date, coup_d_envoi_utc, match_id). texte : fichier des matchs à venir (téléchargé si None). -> nb de lignes ajoutées."""
    P = P or charger(); chemin = chemin or REGISTRE
    if P is None: return 0
    texte = telecharger() if texte is None else texte
    if not texte: return 0
    corr = corr if corr is not None else json.load(open(CORRESPONDANCES, encoding="utf-8"))
    I = index_fixtures(lire_fixtures(texte), corr); ex = lire_registre(chemin); prec = ex[-1]["empreinte"] if ex else ""
    dernier = {r["match_id"]: r["cotes_reference"] for r in ex}; n = 0
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "a", encoding="utf-8") as fh:
        for x in sorted(matchs, key=lambda y: (y.get("coup_d_envoi_utc") or "", y.get("match_id") or "")):
            if not x.get("coup_d_envoi_utc") or not x["coup_d_envoi_utc"] > maintenant: continue        # jamais de relevé après le coup d'envoi
            f = relier(x, I)
            if not f or dernier.get(x["match_id"]) == f["cotes"]: continue
            p = probabilite(f["cotes"], P)
            if p is None: continue
            rec = {"match_id": x["match_id"], "date": x["date"], "coup_d_envoi_utc": x["coup_d_envoi_utc"], "releve_le": maintenant, "division": f["div"],
                   "domicile_fd": f["domicile_fd"], "exterieur_fd": f["exterieur_fd"], "source": SOURCE, "cotes_reference": f["cotes"], "p_juste": round(p, 4)}
            prec = _empreinte(prec, rec); fh.write(json.dumps({**rec, "empreinte": prec}, ensure_ascii=False, separators=(",", ":")) + "\n"); n += 1
            dernier[x["match_id"]] = f["cotes"]
    return n


_CACHE = {}
def releves(chemin=None):
    """{match_id: dernier relevé écrit AVANT le coup d'envoi} (lu une fois par chemin et par taille de fichier)."""
    chemin = chemin or REGISTRE
    cle = (chemin, os.path.getsize(chemin) if os.path.exists(chemin) else 0)
    if cle not in _CACHE:
        R = {}
        for r in lire_registre(chemin):
            if r.get("releve_le", "") < (r.get("coup_d_envoi_utc") or ""): R[r["match_id"]] = r
        _CACHE.clear(); _CACHE[cle] = R
    return _CACHE[cle]


ECART_1X2_MAX = 0.15     # contrôle de qualité : chances 1X2 de BetPawa et de la référence à 15 points au plus (au-delà : cote prise en direct, ou autre match)


def _chances(c):
    try:
        s = 1 / c["1"] + 1 / c["N"] + 1 / c["2"]
        return [1 / c[k] / s for k in ("1", "N", "2")]
    except (KeyError, TypeError, ZeroDivisionError):
        return None


def comparable(x, cotes_reference):
    """La cote BetPawa du match et la référence décrivent-elles le même match au même moment ? Chances 1X2 sans marge à ECART_1X2_MAX près."""
    a, b = _chances((x.get("cotes_betpawa") or {}).get("1x2") or {}), _chances(cotes_reference)
    return bool(a and b) and max(abs(u - v) for u, v in zip(a, b)) <= ECART_1X2_MAX


def evaluer(x, cote, chemin=None):
    """Juste prix du moins de 3,5 du match x face à la cote BetPawa : {p_juste, cote_juste, ecart, au_dessus, ...} ;
    None sans relevé, sans cote, ou si le 1X2 de BetPawa ne ressemble pas à celui de la référence (contrôle de qualité)."""
    r = releves(chemin).get(x.get("match_id"))
    if r is None or not cote or not comparable(x, r["cotes_reference"]): return None
    ecart = r["p_juste"] * cote - 1
    return {"p_juste": r["p_juste"], "cote_juste": round(1 / r["p_juste"], 3), "ecart": round(ecart, 4), "au_dessus": ecart > 0, "source": r["source"],
            "releve_le": r["releve_le"], "division": r["division"], "cotes_reference": r["cotes_reference"]}


def resume_page(P=None):
    """Ce que la page affiche sous l'onglet : méthode et étude (jamais un résultat réel)."""
    P = P or charger()
    if P is None: return None
    return {"source": SOURCE, "calibrage": P["modele"]["calibrage"], "etude": P.get("etude"), "regle": P.get("regle")}
