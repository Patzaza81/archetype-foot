"""Le vrai code d'ARCHETYPE, donné à Gemini avant la liste des matchs (demande de Patrick, 25/12/2026).

Python extrait les fonctions réelles des fichiers (jamais recopiées à la main), avec leur version Git, et les envoie en deux
messages au début de la conversation : la fenêtre invité coupe un message au-delà d'environ 32 000 caractères. Chaque message
se termine par des questions dont la bonne réponse est calculée par le vrai code : c'est la preuve que Gemini a compris.
Lecture seule : aucun moteur n'est modifié.
"""
from __future__ import annotations

import inspect
import json
import re
import subprocess
from pathlib import Path

import verif_categories as VC
import verif_pronostic as V
import verif_regles as VR
from pat_selection import robuste as RB

RACINE = Path(V.__file__).resolve().parent
FICHIERS = ("verif_pronostic.py", "verif_regles.py", "verif_categories.py", "pat_selection/robuste.py")
LIMITE = 30000          # caractères par message ; coupure constatée vers 32 000 (essai du 25/12/2026)


def git(*a: str) -> str:
    return subprocess.run(["git", *a], cwd=RACINE, capture_output=True, text=True).stdout.strip() or "inconnue"


def version(chemin: str) -> str:
    """Empreinte Git du contenu du fichier : elle ne change que si le fichier change."""
    return git("rev-parse", "--short=10", f"HEAD:{chemin}")


def provenance() -> dict:
    return {"commit": git("rev-parse", "--short=10", "HEAD"), "fichiers": {f: version(f) for f in FICHIERS}}


def extrait(chemin: str, objets: list, avant: str = "") -> str:
    corps = "\n\n".join([avant] * bool(avant) + [inspect.getsource(o) for o in objets])
    return f"=== FICHIER {chemin} | empreinte Git {version(chemin)} ===\n{corps}\n"


def fichiers() -> list[list[str]]:
    P = json.loads((RACINE / "data/pat_selection/parametres.json").read_text(encoding="utf-8"))
    R = {k: v for k, v in P["variantes"]["robustes"].items() if k not in ("moins35_filtre",)}
    regles = {k: {c: r.get(c) for c in ("trait", "sens", "seuil")} for k, r in VR.charger().items() if r.get("actif")}
    return [[extrait("verif_pronostic.py", [V._attendus, V._ligne, V._lecture, V._ajuster, V.constat], f"NMIN = {V.NMIN}"),
             extrait("verif_regles.py", [VR.traits, VR.appliquer], f"# règles actives (config/verif_regles.json) : {json.dumps(regles, ensure_ascii=False)}")],
            [extrait("verif_categories.py", [VC.cote_min, VC.caracteristiques, VC.mesures, VC.dans, VC.evaluer],
                     f"NMIN = {VC.NMIN}\nNCHAMP_MIN = {VC.NCHAMP_MIN}\nCOTE_MIN_MARCHE = {VC.COTE_MIN_MARCHE}\nBANDE_COTE = {VC.BANDE_COTE}"),
             extrait("pat_selection/robuste.py", [RB.epreuves, RB.evaluer],
                     '"""' + (RB.__doc__ or "").split("Moins de 3,5 buts de l'onglet")[0] + f'"""\n# réglages (data/pat_selection/parametres.json) : seuil={P["seuil"]}, cote_min={P["cote_min"]}, {json.dumps(R, ensure_ascii=False)}')]]


def questions() -> list[list[tuple[str, str]]]:
    """(question, bonne réponse) ; les réponses sortent du vrai code, pas de ce fichier."""
    cat = VC.caracteristiques(1.5, 1.0, 1.0, 2.75)
    lig = {True: "OUI", False: "NON", "limite": "LIMITE"}
    P = json.loads((RACINE / "data/pat_selection/parametres.json").read_text(encoding="utf-8"))
    freq = lambda a, b: "TIENT" if a > 0.5 and b > 0.5 else "TIENT AVEC RÉSERVE" if a > 0.5 or b > 0.5 else "NE TIENT PAS"
    assert 'pa, pb = A["reussi"] / A["n"] > 0.5, B["reussi"] / B["n"] > 0.5' in inspect.getsource(V.constat)
    passe = lambda t: "OUI" if t > P["seuil"] else "NON"
    x1 = P["variantes"]["robustes"]["x1_points_ext_max"]
    return [[("Le pari est passé 6 fois sur 8 pour l'équipe à domicile et 4 fois sur 8 pour l'équipe à l'extérieur. Verdict des fréquences seules ?", freq(6 / 8, 4 / 8)),
             ("L'équipe à domicile n'a que 3 matchs à domicile. Verdict de constat() ?", "NON ÉVALUABLE"),
             ("Verdict des fréquences TIENT, mais le xG contredit. Verdict après _ajuster() ?", V._ajuster("TIENT", None, False)),
             ("Verdict NE TIENT PAS, les buts attendus confirment mais le xG contredit. Verdict après _ajuster() ?", V._ajuster("NE TIENT PAS", True, False)),
             ("Moins de 3,5 buts, 3,2 buts attendus. Que répond _ligne() : OUI, NON ou LIMITE ?", lig[V._ligne(3.2, 3.5, "moins")]),
             ("Verdict TIENT, règle de marché active et condition non remplie. Nouveau verdict ?", VR.BAS["TIENT"])],
            [("Onglet Catégories : cote minimale du marché plus de 1,5 buts si la page est à 1,26 ?", f"{VC.cote_min('total_plus_1.5', 1.26):.2f}"),
             ("Onglet Catégories : hM = 1,5 ; hC = 1,0 ; aM = 1,0 ; aC = 2,75. Valeur de X1g ?", f"{cat['X1g']:.2f}"),
             ("Même fiche : valeur de dC ?", f"{cat['dC']:.2f}"),
             ("Onglet Robustes : 8 réussites sur 10. Taux après l'épreuve du retrait d'un match, à deux décimales ?", f"{7 / 9:.2f}"),
             ("Onglet Robustes : une épreuve donne exactement 0,70. Est-elle réussie, OUI ou NON ?", passe(0.70)),
             (f"Onglet Robustes, marché X1 : l'extérieur prend 0,9 point par match dehors. L'épreuve est-elle réussie, OUI ou NON ?", "OUI" if 0.9 <= x1 + 1e-9 else "NON")]]


def messages() -> list[str]:
    M, n = [], len(fichiers())
    for k, (F, Q) in enumerate(zip(fichiers(), questions()), 1):
        t = (f"ARCHETYPE Foot, fichiers réels du dépôt GitHub Patzaza81/archetype-foot, commit {git('rev-parse', '--short=10', 'HEAD')}, partie {k} sur {n}. Lis ce code pour comprendre comment les paris sont "
             f"calculés et choisis. Je t'enverrai ensuite une liste de matchs à analyser avec une recherche Google. Pour ce message, pas de recherche : réponds "
             f"seulement aux {len(Q)} questions de la fin, d'après le code, une ligne chacune, exactement sous la forme « Q1 | réponse ».\n\n" + "\n".join(F) +
             "\n=== QUESTIONS ===\n" + "\n".join(f"Q{i}. {q}" for i, (q, _) in enumerate(Q, 1)))
        if len(t) > LIMITE:
            raise ValueError(f"message {k} trop long : {len(t)} caractères")
        M.append(t)
    return M


def corriger(k: int, reponse: str) -> list[dict]:
    """Corrige les réponses de Gemini au message k (0 ou 1)."""
    norme = lambda s: re.sub(r"\s+", " ", s.replace(",", ".").replace("−", "-").replace("*", "").replace("`", "")).strip(" .|\"'«»").upper()
    lu = {}
    for i, r in re.findall(r"Q(\d+)\s*\|\s*([^\n]+)", reponse):
        lu.setdefault(int(i), norme(re.split(r"\s*[|(]", r.strip())[0]))
    out = []
    for i, (q, bonne) in enumerate(questions()[k], 1):
        r, b = lu.get(i, ""), norme(bonne)
        juste = r == b or (re.fullmatch(r"-?\d+\.\d+", b) is not None and re.fullmatch(r"-?\d+(\.\d+)?", r) is not None and abs(float(r) - float(b)) < 0.006)
        out.append({"question": q, "attendu": bonne, "reponse": lu.get(i), "juste": juste})
    return out


def rappel(corrige: list[dict]) -> str:
    """Corrections envoyées au message suivant : Gemini analyse les matchs avec les bonnes réponses sous les yeux."""
    F = [f"- {c['question']} La bonne réponse, calculée par le code, est : {c['attendu']} (tu as répondu : {c['reponse'] or 'rien'})." for c in corrige if not c["juste"]]
    return ("Correction de tes réponses précédentes :\n" + "\n".join(F) + "\n\n") if F else ""
