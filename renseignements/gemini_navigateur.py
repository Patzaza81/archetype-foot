"""Pilotage de l'interface Gemini dans Chromium invité, sans compte Google ni API.

Le navigateur est lancé en mode visible sous Xvfb et enregistré en vidéo pour audit.
Aucun identifiant, cookie ou profil Google n'est utilisé ou conservé.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

PAGE = Path("data/verif_pronostics/page_verif.json")
SORTIE = Path("data/renseignements/gemini_navigateur.json")
CAPTURES = Path("artifacts/gemini/captures")
VIDEOS = Path("artifacts/gemini/videos")
GEMINI_URL = "https://gemini.google.com/app"


def charger(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def matchs_a_venir(page: dict, maximum: int) -> list[dict]:
    maintenant = dt.datetime.now(dt.timezone.utc)
    resultat = []
    for m in page.get("matchs", []):
        if m.get("statut") != "a_venir" or not m.get("match_id"):
            continue
        try:
            ko = dt.datetime.fromisoformat(str(m.get("coup_d_envoi_utc", "")).replace("Z", "+00:00"))
            if ko.tzinfo is None:
                ko = ko.replace(tzinfo=dt.timezone.utc)
            if ko <= maintenant:
                continue
        except ValueError:
            continue
        resultat.append(m)
    resultat.sort(key=lambda x: x.get("coup_d_envoi_utc") or "")
    return resultat[:maximum]


def construire_prompt(m: dict) -> str:
    categories = m.get("categories") or []
    if isinstance(categories, dict):
        categories = categories.get("paris") or []
    if isinstance(categories, dict):
        categories = [p for v in categories.values() for p in (v if isinstance(v, list) else [])]
    selections = []
    for p in categories:
        if not isinstance(p, dict):
            continue
        label = p.get("libelle") or p.get("marche")
        if label:
            selections.append(f"- {label} | cote {p.get('cote', 'non fournie')} | taux observé {p.get('taux', 'non fourni')} | verdict {p.get('verdict', 'non fourni')}")
    bloc = "\n".join(selections[:12]) or "Aucun marché Catégories transmis."
    return f"""Tu es un analyste football qui effectue une recherche documentaire AVANT match.
Match : {m.get('domicile')} – {m.get('exterieur')}
Compétition : {m.get('competition', 'non précisée')}
Coup d'envoi UTC : {m.get('coup_d_envoi_utc', 'non précisé')}

Effectue une recherche Google Search assistée par Gemini sur le web. Ouvre et recoupe les pages pertinentes. N'invente aucun fait. Pour chaque affirmation factuelle, donne un lien source direct et sa date de publication. Si tu ne trouves pas une information, écris « non trouvé ».

Examine séparément :
1. Blessés, suspendus, joueurs incertains et retours, en distinguant confirmé / probable.
2. Classement actuel, points, différence de buts, matchs en retard et enjeu concret.
3. Forme récente et performances domicile/extérieur, avec résultats datés.
4. Style de jeu, système, rythme, pressing et éventuelles absences tactiques.
5. Confrontations directes récentes, sans surpondérer les anciens matchs.
6. Buts en première et seconde période, cartons et discipline si données fiables.
7. Actualités de dernière minute et éventuels changements d'entraîneur.

Marchés ARCHETYPE Foot issus uniquement de l'onglet Catégories :
{bloc}

Termine par un tableau textuel : marché | éléments favorables | éléments défavorables | niveau de confirmation | sources.
Puis donne un verdict indépendant pour chaque marché : CONFORTÉ / À SURVEILLER / CONTREDIT / INFORMATIONS INSUFFISANTES.
Ne modifie ni ne recalibre aucun moteur ARCHETYPE. Ne transforme jamais une absence d'information en confirmation d'un pronostic.
Réponds en français, de façon concise et sourcée."""


def extraire_sources(page) -> list[dict]:
    sources, vus = [], set()
    for a in page.locator("a[href^='http']").all():
        try:
            href = a.get_attribute("href") or ""
            titre = " ".join((a.inner_text(timeout=500) or "").split())
            domaine = urlparse(href).hostname or ""
            if not domaine or "google.com" in domaine or "gemini.google.com" in domaine:
                continue
            if href in vus:
                continue
            vus.add(href)
            sources.append({"titre": titre[:240], "url": href, "domaine": domaine.removeprefix("www.")})
        except Exception:
            continue
    return sources[:30]


def envoyer_prompt(page, prompt: str) -> tuple[str, str]:
    # Les sélecteurs couvrent les variantes de l'interface Gemini, sans contourner une page de connexion.
    if "accounts.google.com" in page.url:
        return "AUTH_REQUIRED", "Gemini redirige vers une authentification Google. Aucune connexion n'a été tentée."
    corps = (page.locator("body").inner_text(timeout=5000) or "").lower()
    if any(x in corps for x in ("verify you are human", "unusual traffic", "captcha")):
        return "BOT_CHECK", "Google affiche une vérification anti-robot. Aucune tentative de contournement."
    champs = page.locator("div[contenteditable='true'], textarea, [role='textbox']")
    champ = None
    for i in range(min(champs.count(), 8)):
        candidat = champs.nth(i)
        try:
            if candidat.is_visible():
                champ = candidat
        except Exception:
            pass
    if champ is None:
        if "sign in" in corps or "se connecter" in corps:
            return "SIGN_IN_REQUIRED", "L'interface affichée exige une connexion pour envoyer un message."
        return "INPUT_NOT_FOUND", "Zone de saisie Gemini introuvable dans l'interface invitée."
    avant = page.locator("model-response").count()
    champ.click()
    champ.fill(prompt)
    bouton = page.get_by_role("button", name=re.compile(r"(send|envoyer)", re.I))
    try:
        if bouton.count() and bouton.last.is_visible():
            bouton.last.click(timeout=3000)
        else:
            champ.press("Enter")
    except Exception:
        champ.press("Enter")
    try:
        page.wait_for_function(
            "(n) => document.querySelectorAll('model-response').length > n && (document.querySelectorAll('model-response')[document.querySelectorAll('model-response').length-1].innerText || '').trim().length > 150",
            arg=avant, timeout=120000
        )
    except PlaywrightTimeout:
        page.wait_for_timeout(12000)
    reponses = page.locator("model-response").all_inner_texts()
    if reponses:
        texte = reponses[-1].strip()
    else:
        texte = (page.locator("main").inner_text(timeout=5000) or "").strip()
    if not texte or len(texte) < 80:
        return "NO_RESPONSE", texte or "Gemini n'a pas rendu de réponse exploitable."
    return "OK", texte[-24000:]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=2)
    args = ap.parse_args()
    page_data = charger(PAGE)
    if not page_data:
        raise SystemExit("page_verif.json absent ou illisible")
    matchs = matchs_a_venir(page_data, max(1, min(args.max, 5)))
    CAPTURES.mkdir(parents=True, exist_ok=True)
    VIDEOS.mkdir(parents=True, exist_ok=True)
    rapports = []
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
        accueil = page.screenshot(path=str(CAPTURES / "00-gemini-invite.png"), full_page=True)
        print(f"[gemini] URL initiale : {page.url}")
        for index, match in enumerate(matchs, 1):
            print(f"[gemini] {index}/{len(matchs)} {match.get('domicile')} - {match.get('exterieur')}")
            rapport = {
                "match_id": match["match_id"], "date": match.get("date"),
                "coup_d_envoi_utc": match.get("coup_d_envoi_utc"),
                "competition": match.get("competition"), "domicile": match.get("domicile"),
                "exterieur": match.get("exterieur"), "statut": "PENDING",
                "methode": "Gemini web UI via Chromium invité sans compte",
                "moteurs_modifies": False,
            }
            if index > 1:
                try:
                    page.goto(GEMINI_URL, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(5000)
                except Exception as exc:
                    rapport.update({"statut": "NAVIGATION_ERROR", "erreur": str(exc)})
                    rapports.append(rapport)
                    continue
            prompt = construire_prompt(match)
            try:
                statut, reponse = envoyer_prompt(page, prompt)
                rapport["statut"] = statut
                rapport["reponse"] = reponse
                rapport["sources"] = extraire_sources(page) if statut == "OK" else []
                rapport["sources_citees"] = len(rapport["sources"])
                rapport["url_gemini"] = page.url
                capture = CAPTURES / f"{index:02d}-{match['match_id']}.png"
                page.screenshot(path=str(capture), full_page=True)
                rapport["capture"] = str(capture)
            except Exception as exc:
                rapport.update({"statut": "ERREUR", "erreur": str(exc)})
            rapports.append(rapport)
        context.close()
        browser.close()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps({
        "genere_le": dt.datetime.now(dt.timezone.utc).isoformat(),
        "methode": "Interface web Gemini dans Chromium visible sous Xvfb; session invitée sans compte ni API",
        "compte_google_utilise": False, "api_gemini_utilisee": False,
        "matchs_demandes": len(matchs), "matchs": rapports,
        "moteurs_modifies": False,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[gemini] statuts : " + ", ".join(x["statut"] for x in rapports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
