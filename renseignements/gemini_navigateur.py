"""Recherche Gemini via Chromium invité, avec validation et historique incrémental.

Aucun compte Google, cookie d'authentification ou API Gemini n'est utilisé.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

PAGE = Path("data/verif_pronostics/page_verif.json")
SORTIE = Path("data/renseignements/gemini_navigateur.json")
CAPTURES = Path("artifacts/gemini/captures")
VIDEOS = Path("artifacts/gemini/videos")
GEMINI_URL = "https://gemini.google.com/app"
MAX_PAR_EXECUTION = 20
ATTENTE_MAX_SECONDES = 180
STABILITE_SECONDES = 12


def charger(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def date_utc(valeur: str | None) -> dt.datetime | None:
    if not valeur:
        return None
    try:
        date = dt.datetime.fromisoformat(str(valeur).replace("Z", "+00:00"))
        return date.replace(tzinfo=dt.timezone.utc) if date.tzinfo is None else date.astimezone(dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def extraire_marches_categories(match: dict) -> list[dict]:
    """Reprend exclusivement m.categories.paris, source exacte de l'onglet Catégories."""
    categories = match.get("categories")
    if not isinstance(categories, dict):
        return []
    paris = categories.get("paris")
    if not isinstance(paris, list):
        return []
    return [
        p for p in paris
        if isinstance(p, dict) and (p.get("libelle") or p.get("marche"))
    ]


def valider_rapport(rapport: dict) -> dict:
    reponse = str(rapport.get("reponse") or "").strip()
    sources = rapport.get("sources") if isinstance(rapport.get("sources"), list) else []
    marches = rapport.get("marches_categories") if isinstance(rapport.get("marches_categories"), list) else []
    verdicts = re.findall(
        r"\b(?:CONFORT[ÉE]|À\s+SURVEILLER|CONTREDIT|INFORMATIONS\s+INSUFFISANTES)\b",
        reponse,
        flags=re.IGNORECASE,
    )
    generation_terminee = bool(
        (rapport.get("validation") or {}).get("controles", {}).get("generation_terminee", False)
    )
    controles = {
        "generation_terminee": generation_terminee,
        "reponse_suffisante": len(reponse) >= 500,
        "au_moins_une_source": len(sources) >= 1,
        "un_verdict_par_marche": len(verdicts) >= len(marches) and len(marches) > 0,
        "marches_categories": len(marches) > 0,
    }
    return {
        "complete": all(controles.values()),
        "controles": controles,
        "nombre_verdicts_detectes": len(verdicts),
        "nombre_marches": len(marches),
        "nombre_sources": len(sources),
    }


def rapport_complet(rapport: dict) -> bool:
    validation = valider_rapport(rapport)
    return rapport.get("statut") == "OK" and validation["complete"]


def matchs_a_venir(page: dict, maximum: int, rapports_existants: list[dict] | None = None) -> list[dict]:
    maintenant = dt.datetime.now(dt.timezone.utc)
    rapports_existants = rapports_existants or []
    deja_complets = {
        r.get("match_id") for r in rapports_existants
        if r.get("match_id") and rapport_complet(r)
    }
    deja_tentes = {r.get("match_id") for r in rapports_existants if r.get("match_id")}
    resultat = []
    for match in page.get("matchs", []):
        if match.get("statut") != "a_venir" or not match.get("match_id"):
            continue
        coup_envoi = date_utc(match.get("coup_d_envoi_utc"))
        if coup_envoi is None or coup_envoi <= maintenant:
            continue
        if not extraire_marches_categories(match):
            continue
        if match["match_id"] in deja_complets:
            continue
        resultat.append(match)
    # Traite d'abord les matchs jamais tentés pour éviter qu'un rapport incomplet bloque la file.
    resultat.sort(key=lambda x: (x.get("match_id") in deja_tentes, date_utc(x.get("coup_d_envoi_utc")) or maintenant))
    return resultat[:max(1, min(int(maximum), MAX_PAR_EXECUTION))]


def construire_prompt(match: dict) -> str:
    marches = extraire_marches_categories(match)
    lignes = []
    for pari in marches:
        categorie = pari.get("categorie") or {}
        taux_categorie = categorie.get("taux_vu")
        seuil = categorie.get("seuil")
        lignes.append(
            f"- {pari.get('libelle') or pari.get('marche')} | code {pari.get('marche')} "
            f"| cote {pari.get('cote', 'non fournie')} "
            f"| taux observé {pari.get('taux', 'non fourni')} "
            f"| taux de catégorie {taux_categorie if taux_categorie is not None else 'non fourni'} "
            f"| seuil catégorie {seuil if seuil is not None else 'non fourni'} "
            f"| verdict statistique {pari.get('verdict', 'non fourni')}"
        )
    bloc = "\n".join(lignes)
    return f"""Tu es un analyste football chargé d'une recherche documentaire AVANT match.
Effectue une recherche Google Search assistée par Gemini. Consulte les résultats web, ouvre les pages pertinentes et recoupe les informations. Ne te contente pas de connaissances générales.

MATCH : {match.get('domicile')} – {match.get('exterieur')}
COMPÉTITION : {match.get('competition', 'non précisée')}
COUP D'ENVOI UTC : {match.get('coup_d_envoi_utc')}

MARCHÉS EXACTS DE L'ONGLET CATÉGORIES ARCHETYPE FOOT :
{bloc}

Recherche :
1. Blessés, suspendus, incertains et retours : nom du joueur, équipe, statut confirmé/probable et source.
2. Classement actuel, points, différence de buts, matchs en retard et enjeu concret.
3. Forme récente et performances domicile/extérieur, avec résultats datés.
4. Style de jeu, système, pressing, rythme et conséquences tactiques des absences.
5. Confrontations directes récentes, sans surpondérer les anciens matchs.
6. Buts par mi-temps et discipline/cartons, uniquement si les données sont fiables.
7. Actualités récentes, changement d'entraîneur et contexte du match.

RÈGLES DE PREUVE :
- Chaque fait affirmé doit avoir au moins une source web cliquable et sa date de publication.
- Privilégie les clubs, ligues, fédérations et médias sportifs reconnus.
- Distingue fait confirmé, information probable et information non trouvée.
- N'invente ni absence, ni classement, ni statistique, ni citation.
- Si une donnée n'est pas disponible, écris « non trouvé ».

FORMAT OBLIGATOIRE — traite CHAQUE marché séparément, sans en omettre :
MARCHÉ : [reprendre le libellé exact]
ÉLÉMENTS FAVORABLES : ...
ÉLÉMENTS DÉFAVORABLES : ...
CONFIRMATION : confirmée / probable / inconnue
VERDICT : CONFORTÉ / À SURVEILLER / CONTREDIT / INFORMATIONS INSUFFISANTES
SOURCES : URL directe + titre + date de publication.

Termine par une synthèse courte. Le verdict statistique ARCHETYPE est une donnée d'entrée, pas une conclusion à recopier. Ne modifie ni ne recalibre aucun moteur ARCHETYPE. Réponds en français."""


def extraire_sources(page) -> list[dict]:
    sources: list[dict] = []
    vues: set[str] = set()
    liens = page.locator("main a[href^='http'], model-response a[href^='http']")
    for index in range(min(liens.count(), 120)):
        lien = liens.nth(index)
        try:
            href = (lien.get_attribute("href") or "").strip()
            titre = " ".join((lien.inner_text(timeout=700) or "").split())
            domaine = (urlparse(href).hostname or "").lower()
            if not href or not domaine:
                continue
            # Gemini peut encapsuler une URL externe dans une redirection Google.
            if domaine == "google.com" or domaine.endswith(".google.com"):
                cible = parse_qs(urlparse(href).query).get("q", []) or parse_qs(urlparse(href).query).get("url", [])
                if cible and cible[0].startswith("http"):
                    href = cible[0]
                    domaine = (urlparse(href).hostname or "").lower()
                elif domaine == "vertexaisearch.cloud.google.com":
                    pass
                else:
                    continue
            if domaine in ("gemini.google.com", "accounts.google.com", "support.google.com", "googleusercontent.com"):
                continue
            if href in vues:
                continue
            vues.add(href)
            sources.append({
                "titre": titre[:240] or domaine,
                "url": href,
                "domaine": domaine.removeprefix("www."),
            })
        except Exception:
            continue
    return sources[:40]


# Google sert deux versions de la page aux invités : avec des balises <model-response>, ou sans (24/12/2026). Dans la seconde,
# la réponse est le bloc du bouton « Copier la réponse », qui n'apparaît qu'une fois la réponse finie. Le bloc ne doit jamais
# contenir la question. Les étiquettes de citation (« Sofascore + 2 ») sont masquées : les adresses restent dans les liens.
LIRE_REPONSE = r"""(avant) => {
  const nom = (b) => (b.getAttribute('aria-label') || b.innerText || '').trim();
  document.querySelectorAll('button').forEach((b) => { if (/^(Voir les détails de la source|View source details)/i.test(nom(b))) b.style.display = 'none'; });
  const R = document.querySelectorAll('model-response');
  if (R.length > avant) return R[R.length - 1].innerText || '';
  const copie = [...document.querySelectorAll('button')].filter((b) => /^(Copier la réponse|Copy response)/i.test(nom(b))).pop();
  let bloc = '';
  for (let e = copie && copie.parentElement; e && e !== document.body; e = e.parentElement) {
    if ([...e.querySelectorAll('button')].some((b) => /^(Copier le prompt|Modifier le prompt|Copy prompt|Edit prompt)/i.test(nom(b)))) break;
    bloc = e.innerText || '';
  }
  return bloc;
}"""


def attendre_fin_generation(page, avant: int) -> tuple[str, str]:
    debut = time.monotonic()
    dernier_texte = ""
    stable_depuis: float | None = None
    texte_final = ""
    while time.monotonic() - debut < ATTENTE_MAX_SECONDES:
        try:
            texte = str(page.evaluate(LIRE_REPONSE, avant)).strip()
        except Exception:
            texte = ""
        boutons = page.locator("button")
        generation_active = False
        for i in range(min(boutons.count(), 80)):
            try:
                bouton = boutons.nth(i)
                if not bouton.is_visible():
                    continue
                aria = (bouton.get_attribute("aria-label") or "").lower()
                titre = (bouton.get_attribute("title") or "").lower()
                if any(mot in aria + " " + titre for mot in ("stop", "arrêter", "interrompre", "cancel response")):
                    generation_active = True
                    break
            except Exception:
                continue
        if texte and len(texte) > 150:
            if texte == dernier_texte:
                if stable_depuis is None:
                    stable_depuis = time.monotonic()
            else:
                dernier_texte = texte
                stable_depuis = time.monotonic()
            if stable_depuis is not None and time.monotonic() - stable_depuis >= STABILITE_SECONDES and not generation_active:
                texte_final = texte
                page.wait_for_timeout(2500)  # laisse les cartes de sources se rendre après le texte
                try:
                    texte_final = str(page.evaluate(LIRE_REPONSE, avant)).strip() or texte
                except Exception:
                    pass
                return "TERMINE", texte_final
        time.sleep(1.5)
    if dernier_texte:
        return "TIMEOUT_INCOMPLET", dernier_texte
    return "NO_RESPONSE", ""


def envoyer_prompt(page, prompt: str, nombre_marches: int) -> tuple[str, str, list[dict], dict]:
    if "accounts.google.com" in page.url:
        return "AUTH_REQUIRED", "Gemini redirige vers une authentification Google. Aucune connexion n'a été tentée.", [], {}
    corps = (page.locator("body").inner_text(timeout=7000) or "").lower()
    if any(x in corps for x in ("verify you are human", "unusual traffic", "captcha")):
        return "BOT_CHECK", "Google affiche une vérification anti-robot. Aucune tentative de contournement.", [], {}
    champs = page.locator("div[contenteditable='true'], textarea, [role='textbox']")
    champ = None
    for i in range(min(champs.count(), 12)):
        candidat = champs.nth(i)
        try:
            if candidat.is_visible():
                champ = candidat
        except Exception:
            pass
    if champ is None:
        if "sign in" in corps or "se connecter" in corps:
            return "SIGN_IN_REQUIRED", "L'interface affichée exige une connexion.", [], {}
        return "INPUT_NOT_FOUND", "Zone de saisie Gemini introuvable dans l'interface invitée.", [], {}
    avant = page.locator("model-response").count()
    champ.click()
    champ.fill(prompt)
    bouton = page.get_by_role("button", name=re.compile(r"(send|envoyer)", re.I))
    try:
        if bouton.count() and bouton.last.is_visible():
            bouton.last.click(timeout=5000)
        else:
            champ.press("Enter")
    except Exception:
        champ.press("Enter")
    etat, reponse = attendre_fin_generation(page, avant)
    sources = extraire_sources(page)
    rapport_test = {
        "longueur_reponse": len(reponse),
        "sources_detectees": len(sources),
        "verdicts_detectes": len(re.findall(
            r"\b(?:CONFORT[ÉE]|À\s+SURVEILLER|CONTREDIT|INFORMATIONS\s+INSUFFISANTES)\b",
            reponse, flags=re.IGNORECASE
        )),
        "marches_attendus": nombre_marches,
    }
    validation = {
        "reponse_suffisante": len(reponse) >= 500,
        "au_moins_une_source": len(sources) >= 1,
        "un_verdict_par_marche": rapport_test["verdicts_detectes"] >= nombre_marches,
        "generation_terminee": etat == "TERMINE",
    }
    complet = all(validation.values())
    statut = "OK" if complet else "INCOMPLET"
    if etat == "NO_RESPONSE":
        statut = "NO_RESPONSE"
    elif etat == "TIMEOUT_INCOMPLET":
        statut = "INCOMPLET"
    return statut, reponse[-120000:], sources, {
        "complete": complet,
        "controles": validation,
        **rapport_test,
        "etat_generation": etat,
    }


COMPTER = r"""() => [...document.querySelectorAll('button')].filter((b) => /^(Copier la réponse|Copy response)/i.test((b.getAttribute('aria-label') || b.innerText || '').trim())).length"""
OCCUPE = r"""() => [...document.querySelectorAll('button')].some((b) => b.offsetParent && /stop|arrêter|interrompre/i.test((b.getAttribute('aria-label') || '') + ' ' + (b.title || '')))"""
CITATIONS = r"""() => [...document.querySelectorAll('button')].map((b) => (b.getAttribute('aria-label') || '').trim()).filter((t) => /^(Voir les détails de la source|View source details)/i.test(t))"""


def poser(page, texte: str, attente: int = 240) -> tuple[str, str]:
    """Pose une question dans la conversation déjà ouverte et attend SA réponse (jamais celle de la question d'avant)."""
    if "accounts.google.com" in page.url:
        return "AUTH_REQUIRED", ""
    corps = (page.locator("body").inner_text(timeout=7000) or "").lower()
    if any(x in corps for x in ("verify you are human", "unusual traffic", "captcha")):
        return "BOT_CHECK", ""
    champs = page.locator("div[contenteditable='true'], textarea, [role='textbox']")
    champ = next((champs.nth(i) for i in reversed(range(min(champs.count(), 12))) if champs.nth(i).is_visible()), None)
    if champ is None:
        return "INPUT_NOT_FOUND", ""
    plus_tard = page.get_by_role("button", name=re.compile(r"^(Pas maintenant|Not now)$", re.I))    # invitation facultative à se connecter : on décline, on reste invité
    if plus_tard.count() and plus_tard.first.is_visible():
        plus_tard.first.click(timeout=4000)
        page.wait_for_timeout(500)
    mr, copies = page.locator("model-response").count(), page.evaluate(COMPTER)
    champ.click()
    champ.fill(texte)
    page.wait_for_timeout(800)
    bouton = page.get_by_role("button", name=re.compile(r"(send|envoyer)", re.I))
    try:
        bouton.last.click(timeout=5000)
    except Exception:
        page.keyboard.press("Enter")
    fin, dernier, stable = time.monotonic() + attente, "", 0
    while time.monotonic() < fin:
        time.sleep(3)
        try:
            # deux versions de la page : nouveau bloc <model-response>, ou nouveau bouton « Copier la réponse »
            pret = page.locator("model-response").count() > mr or page.evaluate(COMPTER) > copies
            occupe = page.evaluate(OCCUPE)
            t = str(page.evaluate(LIRE_REPONSE, mr)).strip() if pret else ""
        except Exception:
            continue
        stable = stable + 1 if t and t == dernier else 0
        dernier = t
        if stable >= 4 and not occupe:
            return "TERMINE", t
    return ("TIMEOUT", dernier) if dernier else ("NO_RESPONSE", "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=10)
    args = ap.parse_args()
    page_data = charger(PAGE)
    if not page_data:
        raise SystemExit("page_verif.json absent ou illisible")

    maintenant = dt.datetime.now(dt.timezone.utc)
    ancien = charger(SORTIE)
    historiques = ancien.get("matchs", []) if isinstance(ancien.get("matchs"), list) else []
    # Conserve les analyses uniquement jusqu'au coup d'envoi ; purge les matchs déjà commencés.
    historiques = [
        r for r in historiques
        if (date_utc(r.get("coup_d_envoi_utc")) or (maintenant + dt.timedelta(days=1))) > maintenant
    ]
    selection = matchs_a_venir(page_data, args.max, historiques)
    print(f"[gemini] matchs à venir avec Catégories : {sum(1 for m in page_data.get('matchs', []) if m.get('statut') == 'a_venir' and date_utc(m.get('coup_d_envoi_utc')) and date_utc(m.get('coup_d_envoi_utc')) > maintenant and extraire_marches_categories(m))}")
    print(f"[gemini] déjà complets conservés : {sum(1 for r in historiques if rapport_complet(r))}")
    print(f"[gemini] nouveaux / à reprendre : {len(selection)}")

    CAPTURES.mkdir(parents=True, exist_ok=True)
    VIDEOS.mkdir(parents=True, exist_ok=True)
    par_id = {r.get("match_id"): r for r in historiques if r.get("match_id")}
    rapports_session = []
    if selection:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, args=["--no-sandbox", "--disable-dev-shm-usage"])
            context = browser.new_context(
                viewport={"width": 1440, "height": 1100},
                locale="fr-FR",
                timezone_id="Africa/Douala",
                record_video_dir=str(VIDEOS),
                record_video_size={"width": 1440, "height": 1100},
            )
            page = context.new_page()
            page.goto(GEMINI_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(7000)
            page.screenshot(path=str(CAPTURES / "00-gemini-invite.png"), full_page=True)
            for index, match in enumerate(selection, 1):
                print(f"[gemini] {index}/{len(selection)} {match.get('domicile')} - {match.get('exterieur')}")
                marches = extraire_marches_categories(match)
                rapport = {
                    "match_id": match["match_id"],
                    "date": match.get("date"),
                    "coup_d_envoi_utc": match.get("coup_d_envoi_utc"),
                    "competition": match.get("competition"),
                    "domicile": match.get("domicile"),
                    "exterieur": match.get("exterieur"),
                    "marches_categories": [
                        {"marche": x.get("marche"), "libelle": x.get("libelle"), "cote": x.get("cote")}
                        for x in marches
                    ],
                    "statut": "PENDING",
                    "methode": "Gemini web UI via Chromium invité sans compte",
                    "moteurs_modifies": False,
                }
                try:
                    if index > 1:
                        page.goto(GEMINI_URL, wait_until="domcontentloaded", timeout=60000)
                        page.wait_for_timeout(5000)
                    statut, reponse, sources, validation = envoyer_prompt(
                        page, construire_prompt(match), len(marches)
                    )
                    rapport.update({
                        "statut": statut,
                        "reponse": reponse,
                        "sources": sources,
                        "sources_citees": len(sources),
                        "validation": validation,
                        "url_gemini": page.url,
                    })
                    capture = CAPTURES / f"{index:02d}-{match['match_id']}.png"
                    page.screenshot(path=str(capture), full_page=True)
                    rapport["capture"] = str(capture)
                except Exception as exc:
                    rapport.update({
                        "statut": "INCOMPLET",
                        "erreur": str(exc),
                        "reponse": "",
                        "sources": [],
                        "validation": {"complete": False, "controles": {"erreur_execution": False}},
                    })
                par_id[match["match_id"]] = rapport
                rapports_session.append(rapport)
            context.close()
            browser.close()

    rapports = list(par_id.values())
    rapports.sort(key=lambda r: r.get("coup_d_envoi_utc") or "")
    resultat = {
        "genere_le": dt.datetime.now(dt.timezone.utc).isoformat(),
        "methode": "Interface web Gemini dans Chromium visible sous Xvfb; session invitée sans compte ni API",
        "compte_google_utilise": False,
        "api_gemini_utilisee": False,
        "matchs_a_venir_avec_categories": sum(
            1 for m in page_data.get("matchs", [])
            if m.get("statut") == "a_venir"
            and date_utc(m.get("coup_d_envoi_utc"))
            and date_utc(m.get("coup_d_envoi_utc")) > maintenant
            and extraire_marches_categories(m)
        ),
        "matchs_demandes_cette_session": len(selection),
        "matchs_complets_conserves": sum(1 for r in rapports if rapport_complet(r)),
        "matchs_incomplets": sum(1 for r in rapports if r.get("statut") != "OK"),
        "matchs": rapports,
        "moteurs_modifies": False,
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[gemini] statuts session : " + ", ".join(x.get("statut", "?") for x in rapports_session))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
