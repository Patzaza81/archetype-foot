import gzip, json, os, re, time
import requests
from bs4 import BeautifulSoup
import scraper_details as sd
os.makedirs("diagnostic/h2h", exist_ok=True); R = []
for u in open("diagnostic/h2h_pages.txt").read().split():
    for nom, url in (("min", u), ("vrai", "https://www.matchendirect.fr" + u[len("https://www.matchendirect.fr"):])):
        if nom == "vrai": continue
        r = requests.get(url, headers=sd.HEADERS, timeout=20); s = BeautifulSoup(r.text, "html.parser"); f = u.split("/")[-1].split("_")[0]
        gzip.open(f"diagnostic/h2h/{f}.html.gz", "wt", encoding="utf-8").write(r.text)
        anc = [(str(x)[:80], x.parent.name) for x in s.find_all(string=re.compile("Confrontations"))]
        R.append({"u": url, "code": r.status_code, "finale": r.url, "taille": len(r.text), "ancres": anc, "lus": len(sd._extrait_matchs_scores(s, r"Confrontations entre les deux équipes")), "h3": [" ".join(h.get_text(" ", strip=True).split())[:80] for h in s.find_all(["h1","h2", "h3"])]})
        time.sleep(1)
json.dump(R, open("diagnostic/h2h/resultat.json", "w"), ensure_ascii=False, indent=1)
