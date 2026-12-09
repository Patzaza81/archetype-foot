# -*- coding: utf-8 -*-
"""ARCHETYPE Selector (expérimental, hors production).

    python -m archetype_selector classement [--jour AAAA-MM-JJ]   classement complet du jour, affiché (rien n'est écrit)
    python -m archetype_selector geler [--jour AAAA-MM-JJ]        classement complet -> data/selector/classement.json + journal immuable
    python -m archetype_selector verifier                         contrôle du journal (chaîne d'empreintes, horodatages, seuils)
    python -m archetype_selector bilan                            pronostics gelés réglés avec les scores réels -> data/selector/bilan.json
    python -m archetype_selector apprendre --pronostics FICHIER   modèle appris sur un rejeu -> data/selector/modele.json
    python -m archetype_selector calibrer --predictions FICHIER   contrôle par marché sur les prédictions hors échantillon du walk-forward
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os

import numpy as np
import pandas as pd

from . import candidats as K, journal as JO, sources as S
from .apprentissage import apprendre, vers_json
from .modele import Modele
from .selecteur import (AUCUNE, apprendre_seuil, avis_marche, classement, controle_marches, plancher_moteurs, seuil_productif, sortie_jour,
                        un_par_match)

DOSSIER = os.path.join(S.RACINE, "data", "selector")
MODELE = os.path.join(DOSSIER, "modele.json")
NON_CALIBRE = "proposé uniquement par {} (sans historique de calibration) : affiché, jamais retenu"


def charger_modele(chemin: str = MODELE) -> tuple[Modele, dict, str]:
    brut = open(chemin, "rb").read(); d = json.loads(brut)
    return Modele.depuis_json(d["modele"]), d, hashlib.sha256(brut).hexdigest()


def verifier_cotes(P: pd.DataFrame, F: dict, maintenant: dt.datetime) -> pd.DataFrame:
    """Cote retenue = meilleure cote BetPawa d'un marché équivalent dans le dernier relevé du flux, à condition que ce relevé soit
    antérieur au moment de la sélection et au coup d'envoi. Sans cote vérifiable, ou sous 1,26 : non éligible (motif écrit)."""
    P = P.copy(); cote, info, motif = [], [], []
    for mid, sig, c0, el, nc in zip(P.match, P.sig, P.cote, P.eligible, P.non_calibres):
        x = F.get(mid) or {}; pris = S.instant(x.get("cotes_prises_le")); ko = S.instant(x.get("coup_d_envoi_utc"))
        eq = S.cotes_equivalentes(x.get("cotes"), int(sig)) if pris is not None and pris <= maintenant and (ko is None or pris < ko) else []
        best = max(eq, key=lambda t: t[1]) if eq else None
        info.append(None if best is None else {"marche": best[0], "cote": best[1], "prise_le": x["cotes_prises_le"], "source": x.get("cotes_fichier"),
                                                "cote_des_moteurs": round(float(c0), 2)})
        cote.append(best[1] if best else float(c0))
        if not el:
            motif.append(NON_CALIBRE.format(nc))
        elif best is None:
            motif.append("cote BetPawa non vérifiable au moment de la sélection")
        elif best[1] < K.COTE_MIN - 1e-9:
            motif.append(f"meilleure cote BetPawa vérifiée {best[1]} < {K.COTE_MIN}")
        else:
            motif.append(None)
    P["cote"] = cote; P["cote_betpawa"] = info; P["motif"] = motif
    P["eligible"] = P.motif.isna()
    return P


def appliquer_controle_marches(P: pd.DataFrame, table: dict | None, suspension_active: bool = False) -> pd.DataFrame:
    """Contrôle par marché (modele.json) : l'historique du marché (n, réussite, Wilson, statut de calibration, contrôle) est joint à chaque
    pronostic. Calibration insuffisante ou absente : le pronostic reste sélectionnable selon le modèle global. Marché remplissant les
    conditions de suspension : écarté si la suspension est active, sinon signalé par une alerte."""
    if table is None:
        return P
    P = P.copy(); info, motif = [], []
    for c, el, mo in zip(P.canon, P.eligible, P.motif):
        i, m = avis_marche(c, table, suspension_active); info.append(i)
        motif.append(mo if mo or not m else m)
    P["calibration_marche"] = info; P["motif"] = motif; P["eligible"] = P.motif.isna()
    return P


def _entrees(C: pd.DataFrame) -> dict:
    cols = [c for c in ("moteur", "marche", "cote", "avis", "gele_le", "cote_prise_le", "empreinte", "source", "versions") if c in C]
    return {k: g[cols].to_dict("records") for k, g in C.groupby(["match", "sig"], sort=False)}


def classement_jour(jour: str, F: dict | None = None, chemin_modele: str = MODELE, racine: str | None = None,
                    maintenant: dt.datetime | None = None) -> dict:
    """Classement complet du jour : tous les matchs du jour pas encore commencés, un pronostic par match ; retenus au-dessus du seuil."""
    maintenant = maintenant or dt.datetime.now(dt.timezone.utc)
    F = F if F is not None else S.flux()
    m, d, sha = charger_modele(chemin_modele)
    cal = d.get("moteurs_calibres") or K.MOTEURS
    L, etat, commences = S.du_jour(F, jour, maintenant, racine)
    for e in K.MOTEURS:
        if e in etat and e not in cal:
            etat[e]["calibre"] = False; etat[e]["note"] = "neutralisé : sans historique de calibration, n'influence ni l'accord, ni les désaccords, ni la cote"
    C = K.table(L)
    P = K.regrouper(C, cal) if len(C) else pd.DataFrame()
    ref = (f"réussite d'ensemble visée : {d['reference']} seul, {d['reference_reussite'] * 100:.1f} % ; aucun retenu sous {d.get('plancher', 0) * 100:.1f} % "
           f"({d['origine']})" if d.get("regle_seuil") == "ensemble+plancher" else f"{d['reference']} seul : {d['reference_reussite'] * 100:.1f} % ({d['origine']})")
    base = {"jour": jour, "gele_le": maintenant.isoformat(timespec="seconds").replace("+00:00", "Z"), "modele_sha256": sha, "moteurs_calibres": cal,
            "sources": etat, "deja_commences": commences}
    if P.empty:
        return {**base, "seuil": d["seuil"], "reference": ref, "retenus": 0, "message": AUCUNE, "classement": []}
    P = verifier_cotes(P, F, maintenant)
    P = appliquer_controle_marches(P, d.get("controle_marches"), bool(d.get("suspension_marches_active", False)))
    E = _entrees(C)
    P["entrees"] = [E.get((a, b), []) for a, b in zip(P.match, P.sig)]
    for c in ("domicile", "exterieur", "coup_d_envoi_utc"):
        P[c] = P.match.map(lambda x: (F.get(x) or {}).get(c))
    return {**base, **sortie_jour(classement(P, m, d["seuil"]), jour, d["seuil"], ref)}


def _ecrire(obj, chemin):
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))


def _afficher(out):
    print(f"{out['jour']} (gel {out['gele_le']}) : {out['retenus']} retenu(s) sur {len(out['classement'])} matchs classés | seuil {out['seuil']} | {out['reference']}")
    for e, v in out["sources"].items():
        print(f"   source {e:15s} {v['statut']}" + (f" ({v.get('pronostics')})" if v.get("pronostics") else "") + (f" : {v['motif']}" if v.get("motif") else "")
              + (" [neutralisé]" if v.get("calibre") is False else ""))
    if out["deja_commences"]:
        print(f"   {len(out['deja_commences'])} match(s) du jour écarté(s) : déjà commencé(s)")
    if out["message"]:
        print(out["message"])
    for r in out["classement"]:
        p = "   -  " if r["probabilite"] is None else f"{r['probabilite']:.3f}"
        print(f"{'RETENU ' if r['retenu'] else '       '}{r['rang']:3d}. {r['domicile']} - {r['exterieur']} | {r['marche']} @ {r['cote']} | p = {p} | "
              f"{r['moteurs'] or '-'}" + (f" | {r['motif']}" if r.get("motif") else "")
              + (f" | calibration du marché {r['calibration_marche']['statut']} (n = {r['calibration_marche'].get('n') or 0}), sélectionnable"
                 if (r.get("calibration_marche") or {}).get("statut") in ("insuffisante", "sans historique") else "")
              + (" | ALERTE marché" if (r.get("calibration_marche") or {}).get("alerte") else ""))


def main(argv=None):
    a = argparse.ArgumentParser(prog="archetype_selector"); sp = a.add_subparsers(dest="cmd", required=True)
    for nom in ("classement", "geler"):
        c = sp.add_parser(nom); c.add_argument("--jour", default=dt.date.today().isoformat())
    g = sp.choices["geler"]; g.add_argument("--sortie", default=os.path.join(DOSSIER, "classement.json")); g.add_argument("--journal", default=JO.CHEMIN)
    v = sp.add_parser("verifier"); v.add_argument("--journal", default=JO.CHEMIN)
    b = sp.add_parser("bilan"); b.add_argument("--journal", default=JO.CHEMIN); b.add_argument("--sortie", default=os.path.join(DOSSIER, "bilan.json"))
    p = sp.add_parser("apprendre"); p.add_argument("--pronostics", required=True); p.add_argument("--sortie", default=MODELE)
    k = sp.add_parser("calibrer"); k.add_argument("--predictions", required=True); k.add_argument("--modele", default=MODELE)
    args = a.parse_args(argv)
    os.makedirs(DOSSIER, exist_ok=True)
    if args.cmd in ("classement", "geler"):
        out = classement_jour(args.jour)
        deja = None
        if args.cmd == "geler":            # écrire avant d'afficher : un affichage interrompu ne doit jamais empêcher le gel
            corps = JO.lignes_du_gel(out, out["modele_sha256"], out["moteurs_calibres"])
            deja = JO.doublon(corps, args.journal)
            if deja:                       # relance sans changement : le journal n'est pas touché, la sortie garde l'heure du gel existant
                out["gele_le"] = deja["gele_le"]
            os.makedirs(os.path.dirname(os.path.abspath(args.sortie)), exist_ok=True)
            _ecrire(out, args.sortie)
            if not deja:
                JO.ajouter(corps, args.journal)
        _afficher(out)
        if args.cmd == "geler":
            print(f"inchangé depuis le gel {deja['run']} : rien n'est ajouté au journal ({args.sortie} réécrit à l'identique)" if deja
                  else f"gelé : {args.sortie} et {args.journal}")
    elif args.cmd == "verifier":
        r = JO.verifier(args.journal); print(json.dumps(r, ensure_ascii=False, indent=1))
        raise SystemExit(0 if r["valide"] else 1)
    elif args.cmd == "bilan":
        r = JO.bilan(S.flux(), args.journal); _ecrire(r, args.sortie)
        print(json.dumps({k: v for k, v in r.items() if k != "pronostics"}, ensure_ascii=False, indent=1))
    elif args.cmd == "calibrer":
        d = json.load(open(args.modele, encoding="utf-8")); W = pd.read_pickle(args.predictions); W = W[W.gagne.notna()]
        U = un_par_match(W, W.p.values); g = U.gagne.astype(float).values
        # seuil : règle « ensemble + plancher » sur tout l'historique hors échantillon (le plus de gagnants sans dégrader la fiabilité)
        d.setdefault("seuil_pli_unitaire", d.get("seuil_unitaire", d["seuil"]))
        d["regle_seuil"] = "ensemble+plancher"; d["plancher"] = round(plancher_moteurs(d["moteurs_validation"], d["reference"]), 4)
        d["seuil_unitaire"] = round(apprendre_seuil(U.p.values, g, d["reference_reussite"]), 6)
        d["seuil"] = round(seuil_productif(U.p.values, g, d["reference_reussite"], d["plancher"]), 6)
        r = U[U.p >= d["seuil"]]
        d["historique_seuil"] = {"retenus": len(r), "reussite": round(float(r.gagne.astype(float).mean()), 4), "pronostics": len(U)}
        # un marché est « réellement faible » si ses retenus sont, de façon significative et répétée, sous le plancher de fiabilité unitaire
        d["controle_marches"] = controle_marches(U.canon.values, U.p.values, g, d["seuil"], d["plancher"], U.jour.values)
        d.setdefault("suspension_marches_active", False)
        d["origine_controle_marches"] = (f"prédictions hors échantillon du walk-forward, saisons {int(W.saison.min())}-{int(W.saison.max())} "
                                         f"({len(U)} pronostics, un par match), seuil {d['seuil']}, marché comparé au plancher {d['plancher']}")
        _ecrire(d, args.modele)
        t = d["controle_marches"]
        print(f"seuil {d['seuil']} (règle ensemble+plancher : cible {d['reference_reussite']}, plancher {d['plancher']}) ; "
              f"seuil unitaire {d['seuil_unitaire']} ; historique : {d['historique_seuil']}")
        print(d["origine_controle_marches"]); print(f"{sum(v['statut'] == 'suffisante' for v in t.values())} marchés à calibration suffisante sur {len(t)} ; "
                                                 f"remplissant les conditions de suspension : {[m for m, v in t.items() if v['suspendu']]} "
                                                 f"(suspension {'active' if d['suspension_marches_active'] else 'désactivée'})")
    elif args.cmd == "apprendre":
        P = pd.read_pickle(args.pronostics); dern = [int(x) for x in sorted(P.saison.unique())[-3:]]
        A = apprendre(P, dern)
        _ecrire(vers_json(A, f"rejeu Football-Data, saisons {int(P.saison.min())}-{int(P.saison.max())}, validation {dern}"), args.sortie)
        print(json.dumps({k: v for k, v in vers_json(A, '').items() if k != 'modele'}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
