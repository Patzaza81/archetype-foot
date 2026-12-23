"""Étude de la règle « Les deux marquent » de Pat sélection (Patrick, 23/12/2026). Usage : python -m etudes.deux_marquent_2026_12.etude
Matchs terminés de l'archive de test, cote BetPawa relevée avant le coup d'envoi, même code que la production (`pat_selection.deux_marquent.evaluer`).
`ecarts_officiels.json` : [points domicile, points extérieur] du tableau Matchendirect relevé avant chaque match (historique du dépôt) ; sinon calcul.
Sortie : etude.json (à part, jamais compté comme résultat réel)."""
import json, os
from pat_selection import deux_marquent as DM, matrice as M

ICI = os.path.dirname(os.path.abspath(__file__))
PERIODES = (("recherche", "2026-09-28", "2026-11-14"), ("validation", "2026-11-15", "2026-12-04"), ("test", "2026-12-05", "2026-12-22"))


def main():
    from pat_selection.suivi import charger_archive
    P = M.charger(variante="btts")
    with open(os.path.join(ICI, "ecarts_officiels.json"), encoding="utf-8") as f: O = json.load(f)
    T = {k: {"dom": [None, d, 1], "ext": [None, e, 1]} for k, (d, e) in O.items()}
    R = {k: {n: [0, 0, 0.0] for n, _, _ in PERIODES} for k in ("regle", "cote_seule", "ecart_trop_grand")}
    for x in charger_archive().values():
        s = x.get("score") or {}
        if s.get("buts_dom") is None or s.get("buts_ext") is None: continue
        per = next((n for n, a, b in PERIODES if a <= x["date"] <= b), None)
        e = DM.evaluer(x, None, P, T) if per else None
        if not e: continue
        c = {k["cle"]: k["passe"] for k in e["conditions"]}; g = int(s["buts_dom"]) > 0 and int(s["buts_ext"]) > 0; cote = e["marches"][0]["cote"]
        for k, ok in (("regle", all(c.values())), ("cote_seule", c["cote"]), ("ecart_trop_grand", c["cote"] and c["domicile_marque"] and not c["ecart"])):
            if ok: r = R[k][per]; r[0] += g; r[1] += 1; r[2] += cote if g else 0
    out = {}
    for k, v in R.items():
        g, n, gain = (sum(z[i] for z in v.values()) for i in range(3))
        out[k] = {"periodes": {p: {"gagnes": z[0], "paris": z[1]} for p, z in v.items()}, "gagnes": g, "paris": n, "reussite": round(g / n, 4), "rendement": round(gain / n - 1, 4)}
    out["periodes"] = {n: [a, b] for n, a, b in PERIODES}
    with open(os.path.join(ICI, "etude.json"), "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__": main()
