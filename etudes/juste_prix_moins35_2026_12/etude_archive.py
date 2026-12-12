"""Étude de l'onglet « −3,5 buts » (Patrick, 12/12/2026) : la règle exacte de l'onglet rejouée sur l'archive BetPawa (cotes du matin, scores connus).

Règle : cote BetPawa du moins de 3,5 >= 1,26 ET au-dessus du juste prix (P juste x cote > 1), juste prix = verif_juste_prix sur les cotes Betfair
de Football-Data 2026-27 (mêmes colonnes que le fichier des matchs à venir ; saison jamais vue par le calibrage). Matchs reliés par
data/correspondances/equipes.json et contrôle de qualité du 1X2 (verif_juste_prix.comparable), comme sur la page. C'est une ÉTUDE (rejeu), jamais un résultat réel : le résultat réel est celui de la
sélection gelée « moins35 » (journal_selections.jsonl). Écrit la clé « etude » de data/verif_pronostics/juste_prix_moins35.json."""
import glob, json, os, sys
RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)
import verif_juste_prix as VJ

COUPURE = "2026-11-04"     # deux moitiés de la période, pour voir si le résultat tient sur chacune


def main():
    P = VJ.charger(); corr = json.load(open(VJ.CORRESPONDANCES, encoding="utf-8"))
    fixtures = []
    for f in sorted(glob.glob(os.path.join(RACINE, "data", "football_data", "raw", "2627", "*.csv"))):
        texte = open(f, encoding="latin-1").read()
        L = VJ.lire_fixtures(texte); div = os.path.basename(f)[:-4]
        for x in L: x["div"] = x["div"] or div
        fixtures += L
    I = VJ.index_fixtures(fixtures, corr)
    vus, tous, retenus = set(), [], []
    import archive_donnees_test as ADT
    for mid, x in sorted(ADT.lire_archive(os.path.join(RACINE, "data", "archive_test"), "2026-09-01", None).items()):     # une version par match, la plus récente (comme la page)
        if True:
            sc = x.get("score") or {}; u = (x.get("cotes_betpawa") or {}).get("over_under_3.5") or {}
            if mid in vus or sc.get("buts_dom") is None or not u.get("moins"): continue
            fx = VJ.relier(x, I)
            if not fx or not VJ.comparable(x, fx["cotes"]): continue          # même contrôle de qualité que la page
            p = VJ.probabilite(fx["cotes"], P)
            if p is None: continue
            vus.add(mid); c = u["moins"]; g = sc["buts_dom"] + sc["buts_ext"] <= 3
            ligne = {"date": x["date"], "cote": c, "gagne": g}; tous.append(ligne)
            if c >= 1.26 and p * c > 1: retenus.append(ligne)
    def bilan(L):
        if not L: return {"paris": 0}
        return {"paris": len(L), "reussis": sum(l["gagne"] for l in L), "taux": round(sum(l["gagne"] for l in L) / len(L), 4),
                "cote_moyenne": round(sum(l["cote"] for l in L) / len(L), 3), "rapport": round(sum((l["cote"] - 1) if l["gagne"] else -1 for l in L) / len(L), 4),
                "du": min(l["date"] for l in L), "au": max(l["date"] for l in L)}
    E = {"methode": "rejeu de la règle de l'onglet sur l'archive BetPawa, juste prix Betfair de Football-Data 2026-27 (jamais vu par le calibrage)",
         "tous_les_moins35_relies": bilan(tous), "retenus": bilan(retenus),
         "retenus_1re_moitie": bilan([l for l in retenus if l["date"] < COUPURE]), "retenus_2e_moitie": bilan([l for l in retenus if l["date"] >= COUPURE]),
         "reference_football_data_2005_2026": "sur 15 saisons de Football-Data, les paris Bet365 au-dessus du juste prix Pinnacle de clôture : +4,8 % (78 945 paris), en dessous : −9,2 % (319 026)"}
    Pj = json.load(open(VJ.PARAMS, encoding="utf-8")); Pj["etude"] = E
    Pj["regle"] = {"marche": VJ.MARCHE, "cote_min": 1.26, "condition": "cote BetPawa au-dessus du juste prix (probabilité juste x cote > 1)", "source": VJ.SOURCE, "decision": "Patrick, 12/12/2026"}
    json.dump(Pj, open(VJ.PARAMS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(E, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
