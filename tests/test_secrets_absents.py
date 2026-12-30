"""Aucun secret dans ce que le site envoie au navigateur, ni dans les réglages et automatisations (30/12/2026, lot 1 de la finalisation)."""
import re
import subprocess
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
MOTIFS = {
    "jeton GitHub": r"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,}",
    "clé Google": r"AIza[0-9A-Za-z_\-]{35}",
    "clé AWS": r"AKIA[0-9A-Z]{16}",
    "jeton signé": r"eyJ[A-Za-z0-9_\-]{15,}\.eyJ[A-Za-z0-9_\-]{15,}\.[A-Za-z0-9_\-]{10,}",
    "clé privée": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "clé sk": r"\bsk-[A-Za-z0-9_\-]{20,}|sk_(?:live|test)_[A-Za-z0-9]{16,}",
    "clé Supabase": r"sb_secret_[A-Za-z0-9_\-]{16,}",
    "jeton Netlify": r"nfp_[A-Za-z0-9]{30,}",
    "mot de passe écrit dans le code": r"(?i)(?:mot_?de_?passe|password|passwd|api_?key|secret)[A-Za-z_]*[\"']?\s*(?::|=(?!=))\s*[\"'][^\"'\s${}<>*]{6,}[\"']",
}
SUFFIXES = {".js", ".mjs", ".html", ".css", ".yml", ".yaml", ".toml", ".jsonc", ".py"}


def fichiers():
    # diagnostic/ : copies de pages d'autres sites, leurs clés publiques ne sont pas les nôtres
    sortie = subprocess.run(["git", "ls-files", "-z"], cwd=RACINE, capture_output=True, check=True).stdout.decode()
    return [f for f in sortie.split("\0") if f and Path(f).suffix in SUFFIXES and not f.startswith(("tests/", "data/", "diagnostic/"))]


def trouver(texte):
    return [nom for nom, motif in MOTIFS.items() if re.search(motif, texte)]


def test_aucun_secret_dans_le_code_publie():
    # le chemin et la nature seulement : la valeur trouvée n'est jamais affichée
    fautes = {f: t for f in fichiers() if (RACINE / f).is_file() and (t := trouver((RACINE / f).read_text(encoding="utf-8", errors="replace")))}
    assert not fautes, fautes


def test_le_controle_voit_un_secret_et_laisse_le_code_normal():
    oui = ['const MOT_DE_PASSE_ATTENDU = "abcdef123";', "password: 'azerty99'", "AKIA" + "A" * 16]
    non = ["token = os.environ['GITHUB_TOKEN']", 'GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}', '<input type="password" name="mot_de_passe">']
    assert all(trouver(x) for x in oui) and not any(trouver(x) for x in non)
