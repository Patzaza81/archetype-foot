"""Collecte des renseignements Gemini — MODE MESURE (rien n'alimente les moteurs).

Matchs suivis (Patrick, 11/12/2026) : ceux d'Analyse Verdict, de l'onglet Catégories et de Best sélection, lus
dans `data/verif_pronostics/page_verif.json` (la page elle-même). Best sélection choisit ses paris parmi ceux de
Catégories (`archetype_verif.js`, calculerBestSelection) : suivre Catégories couvre Best sélection.

Deux passages, une requête Gemini par match :
- `veille` : matchs à venir du lendemain qui ont au moins un pari sur Analyse Verdict ; ceux de Catégories d'abord ;
- `avant_match` : matchs de Catégories (donc de Best sélection) dont le coup d'envoi est dans la fenêtre
  `avant_match_fenetre_minutes`, moment où sortent les compositions officielles.

Gratuité (décision de Patrick du 10/12/2026) : plafond quotidien `plafond_requetes_jour` sous le quota gratuit. Un
refus du quota de la MINUTE : on attend le délai donné par Google et on réessaie ce match une seule fois. Un refus du
quota du JOUR (ou un second refus) arrête la collecte du jour : matchs restants notés « quota », jamais d'essais en
boucle. La limite annoncée par Google est gardée dans `data/renseignements/quota.json`.

    python -m renseignements.collecte --passage veille [--date AAAA-MM-JJ] [--max N] [--essai]
    python -m renseignements.collecte --passage avant_match
    python -m renseignements.collecte --passage modeles        # modèles accessibles à la clé (aucun quota consommé)
    python -m renseignements.collecte --passage diagnostic [--modele M]   # 2 requêtes : sans / avec recherche Google
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

from renseignements import faits as F
from renseignements import gemini as G
from renseignements import registre as R
from renseignements import verification as V

FICHIER_CONFIG = Path("config/renseignements.json")
PASSAGES = ("veille", "avant_match")


def charger_config(fichier: Path = FICHIER_CONFIG) -> dict[str, Any]:
    return json.loads(Path(fichier).read_text(encoding="utf-8"))


def _iso(t: datetime.datetime) -> str:
    return t.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _lire_json(f: str) -> Any:
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _ce(texte: str | None) -> datetime.datetime | None:
    try:
        return datetime.datetime.fromisoformat(str(texte).replace("Z", "+00:00")) if texte else None
    except ValueError:
        return None


def matchs_verdict(cfg: dict[str, Any], maintenant: datetime.datetime) -> list[dict]:
    """Matchs à venir d'Analyse Verdict qui ont au moins un pari, avec les onglets où ils figurent."""
    page = _lire_json(cfg["page_verdict"]) or {}
    moteurs = (_lire_json(cfg["page_moteurs"]) if cfg.get("page_moteurs") else None) or {}   # page Pronostics des moteurs (Patrick, 20/12/2026)
    ids_moteurs = {str(f.get("match_id")) for f in (moteurs.get("a_venir") or [])}
    vus, sel = set(), []
    for m in page.get("matchs") or []:
        mid, ce = m.get("match_id"), _ce(m.get("coup_d_envoi_utc"))
        if not mid or mid in vus or m.get("statut") != "a_venir" or ce is None or ce <= maintenant:
            continue
        onglets = []
        if any((m.get("paris") or {}).values()):
            onglets.append("verdict")
        if (m.get("categories") or {}).get("paris"):
            onglets.append("categories")          # Best sélection en fait partie
        if str(mid) in ids_moteurs:
            onglets.append("moteurs")             # absents vérifiés pour chaque pronostic de la page des moteurs
        if not onglets or not m.get("domicile") or not m.get("exterieur"):
            continue
        vus.add(mid)
        sel.append({"match_id": mid, "domicile": m["domicile"], "exterieur": m["exterieur"],
                    "competition": " ".join(str(m.get("competition") or "").split()),
                    "date": m.get("date") or ce.date().isoformat(), "coup_d_envoi_utc": _iso(ce), "onglets": onglets})
    return sel


def _suivi(cfg: dict[str, Any], m: dict[str, Any]) -> bool:
    """Onglets suivis : `onglets_suivis` de la config ; Catégories seul par défaut (Patrick, 11/12/2026)."""
    return any(o in m["onglets"] for o in cfg.get("onglets_suivis", ["categories"]))       # + « moteurs » (Patrick, 20/12/2026)


def selection_veille(cfg: dict[str, Any], maintenant: datetime.datetime, date_cible: str | None = None) -> list[dict]:
    date_cible = date_cible or (maintenant.astimezone(ZoneInfo("Europe/Paris")).date()
                                + datetime.timedelta(days=1)).isoformat()
    sel = [m for m in matchs_verdict(cfg, maintenant) if m["date"] == date_cible and _suivi(cfg, m)]
    # Catégories (et Best sélection) d'abord : si le plafond du jour est atteint, ce sont eux qui sont couverts.
    return sorted(sel, key=lambda x: ("categories" not in x["onglets"], x["coup_d_envoi_utc"], x["match_id"]))


def selection_avant_match(cfg: dict[str, Any], maintenant: datetime.datetime) -> list[dict]:
    dmin, dmax = cfg["avant_match_fenetre_minutes"]
    debut, fin = _iso(maintenant + datetime.timedelta(minutes=dmin)), _iso(maintenant + datetime.timedelta(minutes=dmax))
    sel = [m for m in matchs_verdict(cfg, maintenant)
           if _suivi(cfg, m) and debut <= m["coup_d_envoi_utc"] <= fin]
    return sorted(sel, key=lambda x: (x["coup_d_envoi_utc"], x["match_id"]))


def _base(m: dict[str, Any], passage: str, cfg: dict[str, Any], consulte_le: str) -> dict[str, Any]:
    return {"match_id": m["match_id"], "passage": passage, "date_match": m["date"], "domicile": m["domicile"],
            "exterieur": m["exterieur"], "competition": m["competition"], "coup_d_envoi_utc": m["coup_d_envoi_utc"],
            "consulte_le": consulte_le, "modele": cfg["modele"], "version_consigne": F.VERSION_CONSIGNE,
            "onglets": m.get("onglets", [])}


def collecter(matchs: list[dict], passage: str, cfg: dict[str, Any], appeler: Callable[[str], G.Reponse],
              maintenant: Callable[[], datetime.datetime], lire_page: Callable = None,
              dossier: Path = R.DOSSIER, pause: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """Collecte une liste de matchs. `appeler(prompt)` fait UNE requête Gemini. Rend le bilan du passage."""
    lire_page = lire_page or (lambda u: V.telecharger(u, cfg["delai_page_source_secondes"],
                                                      cfg["taille_max_page_octets"]))
    quota = R.Quota(cfg["plafond_requetes_jour"], cfg["fuseau_du_quota"], dossier)
    bilan = {"passage": passage, "matchs": len(matchs), "requetes": 0, "deja_collectes": 0, "commences": 0,
             "ok": 0, "introuvable": 0, "erreur": 0, "reponse_illisible": 0, "quota": 0, "arrete": 0, "faits": 0,
             "verifies": 0, "transmissibles": 0}
    arret: str | None = None
    nature_arret: str | None = None
    premiere = True
    for m in matchs:
        if R.deja_collecte(m["match_id"], passage, m["date"], dossier):
            bilan["deja_collectes"] += 1
            continue
        t = maintenant()
        if m["coup_d_envoi_utc"] <= _iso(t):
            bilan["commences"] += 1
            continue
        if arret is None and quota.restantes(t) <= 0:
            arret, nature_arret = "plafond quotidien atteint", "quota"
        if arret:
            res = "quota" if nature_arret == "quota" else "arrete"
            R.ajouter([{"type": "collecte", **_base(m, passage, cfg, _iso(t)), "resultat": res, "raison": arret}],
                      m["date"], dossier)
            bilan[res] += 1
            continue
        if not premiere:
            pause(cfg["pause_entre_requetes_secondes"])
        premiere = False
        quota.compter(t)
        bilan["requetes"] += 1
        try:
            try:
                rep = appeler(F.consigne(m, passage, _iso(t)))
            except G.QuotaEpuise as e:
                # Quota de la MINUTE : on attend le délai donné par Google et on réessaie UNE seule fois ce match.
                if not (e.par_minute and e.attente is not None and e.attente <= cfg.get("attente_max_secondes", 120)):
                    raise
                pause(e.attente + 1)
                t = maintenant()
                quota.compter(t)
                bilan["requetes"] += 1
                rep = appeler(F.consigne(m, passage, _iso(t)))
        except G.QuotaEpuise as e:
            quota.compter(t, quota_atteint=True, limite_google=e.limite)
            arret, nature_arret = str(e), "quota"
            R.ajouter([{"type": "collecte", **_base(m, passage, cfg, _iso(maintenant())), "resultat": "quota",
                        "raison": arret}], m["date"], dossier)
            bilan["quota"] += 1
            continue
        except G.ErreurGemini as e:
            R.ajouter([{"type": "collecte", **_base(m, passage, cfg, _iso(maintenant())), "resultat": "erreur",
                        "raison": str(e)}], m["date"], dossier)
            bilan["erreur"] += 1
            if isinstance(e, G.ErreurConfiguration):       # même cause pour tous les matchs : on n'insiste pas
                arret, nature_arret = str(e), "configuration"
            continue
        consulte = _iso(maintenant())
        base = _base(m, passage, cfg, consulte)
        valides, ecartes, err = F.lire_faits(rep.texte)
        collecte = {"type": "collecte", **base, "recherches": rep.recherches, "sources_ancrage": rep.sources,
                    "ecartes": ecartes}
        if err:
            R.ajouter([{**collecte, "resultat": "reponse_illisible", "raison": err, "texte": rep.texte[:2000]}],
                      m["date"], dossier)
            bilan["reponse_illisible"] += 1
            continue
        lignes = []
        for f in valides:
            ver = V.verifier(f, m, rep.sources, consulte, lire_page)
            transmissible = ver["resultat"] == "verifie" and consulte < m["coup_d_envoi_utc"]
            lignes.append({"type": "fait", **base, "nature": "information",
                           "equipe_cote": f["equipe"],
                           "equipe": m["domicile"] if f["equipe"] == "domicile" else m["exterieur"],
                           "joueur": f.get("joueur"), "categorie": f["categorie"], "statut_annonce": f["statut"],
                           "detail": f.get("detail"), "extrait": f.get("extrait"), "source_url": f["source_url"],
                           "date_publication": f.get("date_publication"), "joueurs": f.get("joueurs"),
                           "verification": ver, "transmissible": transmissible})
            bilan["verifies"] += ver["resultat"] == "verifie"
            bilan["transmissibles"] += transmissible
        resultat = "ok" if valides else "introuvable"
        R.ajouter([{**collecte, "resultat": resultat, "faits": len(valides)}] + lignes, m["date"], dossier)
        bilan[resultat] += 1
        bilan["faits"] += len(valides)
    bilan["arret"], bilan["nature_arret"] = arret, nature_arret
    return bilan


def diagnostic(cfg: dict[str, Any], appeler: Callable = None) -> int:
    """Deux petites requêtes sur le modèle réglé : sans puis avec la recherche Google. Affiche la réponse exacte de
    Google (jamais la clé). Sert à savoir ce que le niveau gratuit permet vraiment. Compte 2 requêtes au quota, même
    si le quota du jour est marqué atteint : c'est justement ce qu'on veut comprendre."""
    cle = G.cle_api()
    if not cle:
        print("[renseignements] GEMINI_API_KEY absente.")
        return 1
    appeler = appeler or (lambda recherche: G.appeler("Réponds seulement : OK. Quel jour sommes-nous ?", cle,
                                                      cfg["modele"], 60, recherche=recherche))
    quota = R.Quota(cfg["plafond_requetes_jour"], cfg["fuseau_du_quota"], R.DOSSIER)   # dossier lu à l'appel
    for recherche in (False, True):
        quota.compter(datetime.datetime.now(datetime.timezone.utc))
        libelle = f"{cfg['modele']} {'AVEC' if recherche else 'sans'} recherche Google"
        try:
            r = appeler(recherche)
            print(f"[diagnostic] {libelle} : OK, {len(r.sources)} source(s) d'ancrage, texte : {r.texte[:120]!r}")
        except G.ErreurGemini as e:
            print(f"[diagnostic] {libelle} : REFUS ({type(e).__name__}) {str(e)[:600]}")
    return 0


def afficher_modeles(cfg: dict[str, Any]) -> int:
    cle = G.cle_api()
    if not cle:
        print("[renseignements] GEMINI_API_KEY absente.")
        return 1
    try:
        modeles = G.lister_modeles(cle)
    except G.ErreurGemini as e:
        print(f"[renseignements] liste des modèles impossible : {e}")
        return 1
    print(f"[renseignements] {len(modeles)} modèle(s) accessible(s) à cette clé :")
    for m in modeles:
        print(f"  {'->' if m == cfg['modele'] else '  '} {m}")
    print(f"[renseignements] modèle réglé : {cfg['modele']} "
          f"({'accessible' if cfg['modele'] in modeles else 'NON accessible : changer « modele » dans la config'})")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--passage", choices=PASSAGES + ("modeles", "diagnostic"), required=True)
    ap.add_argument("--modele", help="remplace le modèle de la config pour ce lancement")
    ap.add_argument("--date", help="veille : date des matchs (AAAA-MM-JJ), par défaut demain (heure de Paris)")
    ap.add_argument("--max", type=int, help="nombre maximal de matchs")
    ap.add_argument("--essai", action="store_true", help="aucun appel : affiche la sélection et la première consigne")
    a = ap.parse_args(argv)
    cfg = charger_config()
    if a.modele:
        cfg = {**cfg, "modele": a.modele}
    if a.passage == "modeles":
        return afficher_modeles(cfg)
    if a.passage == "diagnostic":
        return diagnostic(cfg)
    maintenant = lambda: datetime.datetime.now(datetime.timezone.utc)  # noqa: E731
    t = maintenant()
    matchs = selection_veille(cfg, t, a.date) if a.passage == "veille" else selection_avant_match(cfg, t)
    if a.max is not None:
        matchs = matchs[:a.max]
    print(f"[renseignements] passage {a.passage} : {len(matchs)} match(s) sélectionné(s)")
    if a.essai:
        for m in matchs[:20]:
            print(f"  {m['coup_d_envoi_utc']}  {'+'.join(m['onglets']):20} {m['domicile']} - {m['exterieur']}  "
                  f"({m['competition']})")
        if matchs:
            print("\n--- consigne du premier match ---\n" + F.consigne(matchs[0], a.passage, _iso(t)))
        return 0
    cle = G.cle_api()
    if not cle:
        print("[renseignements] GEMINI_API_KEY absente : aucune collecte (rien n'est écrit).")
        return 0
    if not matchs:
        return 0
    try:
        modeles = G.lister_modeles(cle)
    except G.ErreurGemini as e:
        modeles = None
        print(f"[renseignements] liste des modèles illisible ({e}) : collecte tentée quand même")
    if modeles is not None and cfg["modele"] not in modeles:
        # Annotation visible dans GitHub Actions, sans faire échouer le run (sinon un e-mail d'échec toutes les heures).
        print(f"::error::Renseignements : le modèle « {cfg['modele']} » n'est pas accessible à cette clé, aucune "
              f"collecte. Modèles accessibles : {', '.join(modeles) or 'aucun'}")
        return 0
    appeler = lambda p: G.appeler(p, cle, cfg["modele"], cfg["delai_reponse_gemini_secondes"])  # noqa: E731
    bilan = collecter(matchs, a.passage, cfg, appeler, maintenant)
    print("[renseignements] " + json.dumps(bilan, ensure_ascii=False))
    if bilan["nature_arret"] == "configuration":
        print(f"::error::Renseignements : passage arrêté, erreur de configuration : {bilan['arret'][:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
