"""Journal gelé de Best sélection (verif_best_journal.py) : même choix que la page, gel, règlement, bilan."""
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

import verif_best_journal as B


def _p(marche, score, taux=0.8, cote=1.4, verdict="TIENT", vu=0.9, seuil=0.7, exclu=False):
    p = {"marche": marche, "cote": cote, "taux": taux, "verdict": verdict, "categorie": {"taux_vu": vu, "seuil": seuil, "marge": 0.1, "vus": [9, 10]}}
    p["matrice"] = {"exclu": True} if exclu else {"score": score, "note": score}
    return p


def _m(mid, paris, ko="2026-12-20T15:00:00Z", statut="a_venir"):
    return {"match_id": mid, "statut": statut, "coup_d_envoi_utc": ko, "domicile": f"D{mid}", "exterieur": f"E{mid}", "competition": "C", "categories": {"paris": paris}}


MAINTENANT = datetime(2026, 12, 19, 12, tzinfo=timezone.utc)


# ---------- choix : doit retenir ----------
def test_cinq_meilleurs_par_jour_et_par_marche():
    d = {"matchs": [_m(f"m{i}", [_p("total_moins_3.5", 0.5 + i / 100)]) for i in range(8)]}
    S = B.selection(d)
    assert sorted(S) == ["m3", "m4", "m5", "m6", "m7"] and S["m7"]["rang"] == 1 and S["m3"]["rang"] == 5


def test_ordre_des_marches_un_match_une_fois():          # le +1,5 passe avant le moins de 3,5 : le match est pris par le +1,5
    d = {"matchs": [_m("a", [_p("total_moins_3.5", 0.99), _p("total_plus_1.5", 0.5)])]}
    assert B.selection(d)["a"]["marche_best"] == "+1,5 buts"


def test_deux_jours_comptes_a_part():
    d = {"matchs": [_m(f"x{i}", [_p("1", 0.7)], ko="2026-12-20T15:00:00Z") for i in range(5)] + [_m("y", [_p("1", 0.1)], ko="2026-12-21T15:00:00Z")]}
    assert "y" in B.selection(d)


# ---------- choix : doit écarter ----------
def test_ne_tient_pas_ecarte():
    assert B.selection({"matchs": [_m("a", [_p("1", 0.9, verdict="NE TIENT PAS")])]}) == {}


def test_marche_exclu_ou_sous_le_seuil_ecarte():
    d = {"matchs": [_m("a", [_p("12", 0.9)]), _m("b", [_p("1", 0.9, exclu=True)]), _m("c", [_p("2", 0.9, vu=0.5, seuil=0.6)])]}
    assert B.selection(d) == {}


def test_match_deja_commence_ou_sans_heure_ecarte():
    d = {"matchs": [_m("a", [_p("1", 0.9)], statut="termine"), _m("b", [_p("1", 0.9)], ko=None)]}
    assert B.selection(d) == {}


# ---------- gel, règlement, bilan ----------
def test_gel_reglement_bilan(tmp_path):
    j = tmp_path / "best" / "journal.jsonl"
    d = {"matchs": [_m("a", [_p("total_moins_3.5", 0.8, cote=1.30)]), _m("b", [_p("1", 0.8, cote=1.50)])]}
    assert B.geler(d, MAINTENANT, j) == 2
    assert B.geler(d, MAINTENANT, j) == 0                                    # rien n'a changé : aucune ligne
    d2 = {"matchs": [_m("a", [_p("total_moins_3.5", 0.8, cote=1.30)])]}
    assert B.geler(d2, MAINTENANT, j) == 1                                   # b sorti de Best sélection avant le match : retiré
    assert set(B.derniers(B._lire(j))) == {"a"}
    assert B.resultats({"a": {"buts_dom": 2, "buts_ext": 1}, "b": {"buts_dom": 1, "buts_ext": 0}}, j) == 1
    b = B.bilan(j)
    assert b["tout"]["paris"] == 1 and b["tout"]["gagnes"] == 1 and b["par_marche"]["Moins de 3,5 buts"]["reussite"] == 1.0


def test_gel_apres_coup_d_envoi_ne_compte_pas(tmp_path):
    j = tmp_path / "journal.jsonl"
    d = {"matchs": [_m("a", [_p("1", 0.8)], ko="2026-12-19T11:00:00Z")]}
    assert B.geler(d, MAINTENANT, j) == 0


# ---------- même choix que la page (archetype_verif.js) ----------
@pytest.mark.skipif(shutil.which("node") is None or not B.PAGE.exists(), reason="node ou page absents")
def test_meme_choix_que_la_page(tmp_path):
    js = tmp_path / "p.js"
    js.write_text("""const fs=require('fs'),vm=require('vm');
const ctx={console,document:{getElementById:()=>null,addEventListener:()=>{},querySelectorAll:()=>[]},window:{addEventListener:()=>{},location:{hash:''}},
location:{hash:''},fetch:()=>new Promise(()=>{}),setTimeout,Intl,Date,Math,JSON,Map,Set,Number,String,Array,Object};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],'utf8')+'\\n;globalThis.__c=calculerBestSelection;',ctx);
const R=ctx.__c(JSON.parse(fs.readFileSync(process.argv[3],'utf8')));const o={};for(const [k,b] of R)o[k]=[b.pari.marche,b.marche,b.rang];console.log(JSON.stringify(o));""")
    racine = Path(B.__file__).resolve().parent
    attendu = json.loads(subprocess.check_output(["node", str(js), str(racine / "archetype_verif.js"), str(B.PAGE)]))
    d = json.loads(B.PAGE.read_text(encoding="utf-8"))
    assert {k: [b["pari"]["marche"], b["marche_best"], b["rang"]] for k, b in B.selection(d).items()} == attendu
