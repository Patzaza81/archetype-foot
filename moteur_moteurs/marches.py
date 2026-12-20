"""Marchés communs de la page « Pronostics des moteurs » (Patrick, 20/12/2026).

Chaque moteur écrit ses marchés avec ses propres codes (Sigma : codes BetPawa, Pat sélection : `dc_x1`, Trident : `u35`…). Ici tout est
traduit dans les codes d'Analyse Verdict (`1N`, `total_moins_3.5`, `N2&total_moins_4.5`, `dom_moins_2.5`…), pour comparer les moteurs
sur le MÊME marché. Un code non reconnu donne None : le pari est ignoré, jamais compté perdu ni gagné."""
from __future__ import annotations

import re
from typing import Callable

ISSUES: dict[str, Callable[[int, int], bool]] = {
    "1": lambda h, a: h > a, "N": lambda h, a: h == a, "2": lambda h, a: h < a,
    "1N": lambda h, a: h >= a, "N2": lambda h, a: h <= a, "12": lambda h, a: h != a}
NOM_ISSUE = {"1": "{dom} gagne", "N": "Match nul", "2": "{ext} gagne", "1N": "{dom} ou nul", "N2": "{ext} ou nul", "12": "Pas de match nul"}

# codes propres à certains moteurs -> code commun
ALIAS = {
    # Pat sélection
    "btts": "btts_oui", "dc_x1": "1N", "dc_x2": "N2", "dom_plus15": "dom_plus_1.5", "ext_plus15": "ext_plus_1.5", "plus15": "total_plus_1.5",
    "plus25": "total_plus_2.5", "moins35": "total_moins_3.5", "victoire_dom": "1", "x1_moins45": "1N&total_moins_4.5", "x1_plus15": "1N&total_plus_1.5",
    # Élites
    "victoire_domicile": "1", "plus_1_5": "total_plus_1.5", "double_chance_1x": "1N", "dc_moins_4_5": "1N&total_moins_4.5",
    # Trident
    "o15": "total_plus_1.5", "o25": "total_plus_2.5", "u25": "total_moins_2.5", "u35": "total_moins_3.5", "u45": "total_moins_4.5",
    "dom_1plus": "dom_plus_0.5", "dom_2plus": "dom_plus_1.5", "dom_moins15": "dom_moins_1.5", "dom_moins25": "dom_moins_2.5",
    "ext_1plus": "ext_plus_0.5", "ext_2plus": "ext_plus_1.5", "ext_moins15": "ext_moins_1.5", "ext_moins25": "ext_moins_2.5",
    "cs_dom_non": "ext_plus_0.5", "cs_ext_non": "dom_plus_0.5", "hdom15": "hcp_dom_+1.5", "hext15": "hcp_ext_+1.5",
    "1N_u45": "1N&total_moins_4.5", "N2_o15": "N2&total_plus_1.5", "12_o15": "12&total_plus_1.5",
    # Analyse Verdict (cages inviolées)
    "cage_dom_non": "ext_plus_0.5", "cage_ext_non": "dom_plus_0.5", "cage_dom_oui": "ext_moins_0.5", "cage_ext_oui": "dom_moins_0.5",
}
RE_TOTAL = re.compile(r"^(total|dom|ext)_(plus|moins)_(\d+(?:\.\d+)?)$")
RE_HCP = re.compile(r"^hcp_(dom|ext)_([+-]\d+(?:\.\d+)?)$")


def _ligne(x: str) -> str:
    return f"{float(x):g}" if "." in x else f"{float(x):.1f}"


# un handicap ±0,5 est exactement une issue ou une double chance : même marché, mêmes règles (avance au classement pour X1/X2)
HCP_DC = {"hcp_dom_+0.5": "1N", "hcp_ext_+0.5": "N2", "hcp_dom_-0.5": "1", "hcp_ext_-0.5": "2"}


def canon(code: str | None) -> str | None:
    """Code d'un moteur -> code commun (format d'Analyse Verdict). None si le marché n'est pas reconnu."""
    if not code:
        return None
    c = str(code).strip()
    c = ALIAS.get(c, c)
    if "|" in c:                                                   # codes BetPawa (Sigma, Sigma Europe)
        p = c.split("|"); k = p[0]
        if k in ("1x2", "double_chance") and len(p) == 2:
            return p[1] if p[1] in ISSUES else None
        if k == "btts" and len(p) == 2:
            return "btts_oui" if p[1].lower() == "oui" else "btts_non"
        m = re.match(r"^over_under_(domicile_|exterieur_)?(\d+(?:\.\d+)?)$", k)
        if m and len(p) == 2 and p[1] in ("plus", "moins"):
            qui = {"domicile_": "dom", "exterieur_": "ext", None: "total"}[m.group(1)]
            return f"{qui}_{p[1]}_{_ligne(m.group(2))}"
        m = re.match(r"^(dc|1x2)_total_(\d+(?:\.\d+)?)$", k)
        if m and len(p) == 3 and p[1] in ISSUES and p[2] in ("plus", "moins"):
            return f"{p[1]}&total_{p[2]}_{_ligne(m.group(2))}"
        if k in ("dc_btts", "1x2_btts") and len(p) == 3 and p[1] in ISSUES:
            return f"{p[1]}&btts_{'oui' if p[2].lower() == 'oui' else 'non'}"
        m = re.match(r"^handicap_(-?\d+(?:\.\d+)?)$", k)
        if m and len(p) == 2 and p[1] in ("domicile", "exterieur"):
            h = float(m.group(1))
            c = f"hcp_dom_{h:+g}" if p[1] == "domicile" else f"hcp_ext_{-h:+g}"
            return HCP_DC.get(c, c)
        if k in ("cages_inviolees_domicile", "cages_inviolees_exterieur") and len(p) == 2:
            dom = k.endswith("domicile")
            return ("ext" if dom else "dom") + ("_plus_0.5" if p[1] == "non" else "_moins_0.5")
        return None
    if "&" in c:
        parties = [canon(x) for x in c.split("&")]
        return None if None in parties else "&".join(parties)
    if c in ISSUES or c in ("btts_oui", "btts_non"):
        return c
    m = RE_TOTAL.match(c)
    if m:
        return f"{m.group(1)}_{m.group(2)}_{_ligne(m.group(3))}"
    if RE_HCP.match(c):
        return HCP_DC.get(c, c)
    return None


def gagne(code: str, h: int, a: int) -> bool | None:
    """Règlement d'un code commun sur le score final (h = buts du domicile, a = de l'extérieur)."""
    if "&" in code:
        r = [gagne(c, h, a) for c in code.split("&")]
        return None if None in r else all(r)
    if code in ISSUES:
        return ISSUES[code](h, a)
    if code in ("btts_oui", "btts_non"):
        return (h > 0 and a > 0) == (code == "btts_oui")
    m = RE_TOTAL.match(code)
    if m:
        v = {"total": h + a, "dom": h, "ext": a}[m.group(1)]; ligne = float(m.group(3))
        return v > ligne if m.group(2) == "plus" else v < ligne
    m = RE_HCP.match(code)
    if m:
        hcp = float(m.group(2))
        return h + hcp > a if m.group(1) == "dom" else a + hcp > h
    return None


def _fr(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def libelle(code: str, dom: str = "Domicile", ext: str = "Extérieur") -> str:
    """Libellé simple du pari, avec le nom des équipes."""
    if "&" in code:
        return " + ".join(libelle(c, dom, ext) if i == 0 else libelle(c, dom, ext)[0].lower() + libelle(c, dom, ext)[1:]
                          for i, c in enumerate(code.split("&")))
    if code in NOM_ISSUE:
        return NOM_ISSUE[code].format(dom=dom, ext=ext)
    if code == "btts_oui":
        return "Les deux équipes marquent"
    if code == "btts_non":
        return "Les deux équipes ne marquent pas toutes les deux"
    m = RE_TOTAL.match(code)
    if m:
        qui, sens, ligne = m.group(1), m.group(2), float(m.group(3))
        if qui == "total":
            return f"{'Plus' if sens == 'plus' else 'Moins'} de {_fr(ligne)} buts"
        nom = dom if qui == "dom" else ext
        if ligne == 0.5 and sens == "plus":
            return f"{nom} marque"
        if ligne == 0.5:
            return f"{nom} ne marque pas"
        return f"{nom} {'plus' if sens == 'plus' else 'moins'} de {_fr(ligne)} buts"
    m = RE_HCP.match(code)
    if m:
        return f"{dom if m.group(1) == 'dom' else ext} handicap {m.group(2).replace('.', ',')}"
    return code


def au_meme_lieu(code: str, matchs_dom: list[dict], matchs_ext: list[dict]) -> dict[str, dict]:
    """Le pari rejoué sur les matchs de la saison de chaque équipe à SON lieu : l'équipe qui reçoit à domicile, celle qui se déplace à
    l'extérieur. Un match de l'équipe qui se déplace (marqués m, encaissés e, à l'extérieur) se lit comme le score domicile e – extérieur m."""
    def bloc(L, dom):
        ok, n, bm, be = 0, 0, 0, 0
        for x in L:
            m, e = int(x["buts_marques"]), int(x["buts_encaisses"])
            r = gagne(code, m, e) if dom else gagne(code, e, m)
            if r is None:
                continue
            n += 1; ok += bool(r); bm += m; be += e
        return {"passe": ok, "joues": n, "marques": round(bm / n, 2) if n else None, "encaisses": round(be / n, 2) if n else None}
    return {"dom": bloc(matchs_dom, True), "ext": bloc(matchs_ext, False)}


def famille(code: str) -> str:
    """Famille d'affichage (onglets de la page)."""
    if "&" in code:
        return "Combinés"
    if code in ISSUES:
        return "Résultat et double chance"
    if code.startswith("total_") or code.startswith("btts"):
        return "Buts du match"
    return "Buts d'une équipe"
