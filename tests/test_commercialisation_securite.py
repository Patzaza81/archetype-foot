"""Garde-fous minimaux pour les pages commerciales statiques ARCHETYPE Foot."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CommercialisationSecuriteTests(unittest.TestCase):
    def lire(self, chemin):
        return (ROOT / chemin).read_text(encoding="utf-8")

    def test_admin_ne_simule_pas_une_authentification_locale(self):
        js = self.lire("admin.js")
        html = self.lire("admin.html")
        self.assertNotIn("MOT_DE_PASSE_ATTENDU", js)
        self.assertNotIn("UTILISATEUR_ATTENDU", js)
        self.assertNotIn("sessionStorage", js)
        self.assertIn("diagnostic public", html.lower())

    def test_pages_compte_ne_collectent_pas_de_secrets_sans_backend(self):
        for chemin in ("compte.html", "inscription.html", "abonnement.html"):
            with self.subTest(page=chemin):
                html = self.lire(chemin).lower()
                self.assertNotIn("<form", html)
                self.assertNotIn('type="password"', html)
                self.assertNotIn('type="tel"', html)

    def test_assets_cloudflare_excluent_sources_et_documents(self):
        ignore = self.lire(".assetsignore")
        for motif in ("docs", "etudes", "*.py", "requirements.txt", ".github", "tests"):
            with self.subTest(motif=motif):
                self.assertIn(motif, ignore)

    def test_pages_disent_que_les_services_ne_sont_pas_ouverts(self):
        compte = self.lire("compte.html").lower()
        inscription = self.lire("inscription.html").lower()
        abonnement = self.lire("abonnement.html").lower()
        self.assertIn("pas encore", compte)
        self.assertIn("pas encore", inscription)
        self.assertIn("aucun paiement", abonnement)


if __name__ == "__main__":
    unittest.main()
