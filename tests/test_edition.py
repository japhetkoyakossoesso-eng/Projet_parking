"""
Tests des éditions des statistiques (Partie 3) : vue/edition.py.

Les éditions ne calculent rien : on leur donne un petit dictionnaire de
statistiques écrit à la main et on vérifie le fichier produit.
"""

import os
import tempfile
import unittest
from datetime import date

from vue.edition import EditionTexte, EditionHTML, EditionImage, editer


def statsExemple():
    """:return: des statistiques fixes : 2 places (A1 libre, A2 occupée)"""
    return {
        "nbPassages": 7,
        "passagesParJour": {date(2026, 12, 1): 4, date(2026, 12, 2): 3},
        "dureeMoyenne": 95.0,
        "tauxOccupation": 0.5,
        "clientsReguliers": ["Alice"],
        "seuilRegulier": 3,
        "activiteParService": {"Maintenance": 1, "Entretien": 0, "Livraison": 2},
        "servicesEffectues": {"Maintenance": 1, "Entretien": 0, "Livraison": 1},
        "passagesPartenaire": 1,
        "passagesParVoiture": [("AB-123-CD", 4, 0), ("EF-456-GH", 3, 1)],
        "places": [("A1", True), ("A2", False)],
    }


class ContexteEdition(unittest.TestCase):
    """Un dossier temporaire pour ne pas laisser de fichiers après les tests."""

    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.stats = statsExemple()

    def tearDown(self):
        self.dossier.cleanup()

    def editer(self, edition, nom):
        """Édite les stats dans le dossier temporaire et renvoie le texte du fichier."""
        chemin = os.path.join(self.dossier.name, nom)
        edition.editer(self.stats, chemin)
        with open(chemin, encoding="utf-8") as f:
            return f.read()


class TestEditionTexte(ContexteEdition):

    def test_edition_texte_cree_fichier(self):
        """Le fichier existe et contient le nombre de passages."""
        texte = self.editer(EditionTexte(), "stats.txt")
        self.assertIn("Passages à DreamPark : 7", texte)

    def test_edition_texte_duree_lisible(self):
        """95 minutes s'affichent « 1 h 35 min »."""
        self.assertIn("1 h 35 min", EditionTexte().contenu(self.stats))

    def test_edition_texte_trace_par_voiture(self):
        """Chaque voiture apparaît avec ses passages DreamPark / partenaire."""
        self.assertIn("EF-456-GH : 3 / 1", EditionTexte().contenu(self.stats))

    def test_edition_texte_sans_passage(self):
        """Parking jamais utilisé : pas d'erreur, « aucun passage terminé »."""
        self.stats.update(nbPassages=0, passagesParJour={}, dureeMoyenne=None,
                          passagesParVoiture=[], clientsReguliers=[])
        self.assertIn("aucun passage terminé", EditionTexte().contenu(self.stats))


class TestEditionHTML(ContexteEdition):

    def test_edition_html_contient_tableau(self):
        """La page contient un tableau et le taux d'occupation."""
        html = self.editer(EditionHTML(), "stats.html")
        self.assertIn("<table>", html)
        self.assertIn("50 %", html)

    def test_edition_html_echappe_les_noms(self):
        """Un nom avec < et & ne casse pas la page."""
        self.stats["clientsReguliers"] = ["<Bob & Co>"]
        html = EditionHTML().contenu(self.stats)
        self.assertIn("&lt;Bob &amp; Co&gt;", html)
        self.assertNotIn("<Bob", html)


class TestEditionImage(ContexteEdition):

    def test_edition_image_svg(self):
        """Le fichier est un SVG avec un rectangle par place."""
        svg = self.editer(EditionImage(), "plan.svg")
        self.assertTrue(svg.startswith("<svg"))
        self.assertEqual(svg.count('class="place"'), 2)

    def test_edition_image_couleurs(self):
        """A1 libre en vert, A2 occupée en rouge."""
        svg = EditionImage().contenu(self.stats)
        lignes = [l for l in svg.splitlines() if 'class="place"' in l]
        self.assertIn(EditionImage.VERT, lignes[0])
        self.assertIn(EditionImage.ROUGE, lignes[1])

    def test_edition_renvoie_chemin(self):
        """editer renvoie le chemin donné."""
        chemin = os.path.join(self.dossier.name, "plan.svg")
        self.assertEqual(EditionImage().editer(self.stats, chemin), chemin)

    def test_edition_dossier_inexistant(self):
        """Dossier qui n'existe pas : OSError (l'appelant affiche un message)."""
        chemin = os.path.join(self.dossier.name, "absent", "plan.svg")
        with self.assertRaises(OSError):
            EditionImage().editer(self.stats, chemin)


class TestChoixDuFormat(ContexteEdition):
    """La fonction editer(format, stats, chemin) choisit la bonne édition (dans la vue)."""

    def test_editer_les_trois_formats(self):
        """Chaque format crée son fichier."""
        for format, nom in (("texte", "s.txt"), ("html", "s.html"), ("image", "s.svg")):
            chemin = os.path.join(self.dossier.name, nom)
            self.assertEqual(editer(format, self.stats, chemin), chemin)
            self.assertTrue(os.path.getsize(chemin) > 0)

    def test_editer_format_inconnu(self):
        """Un format inconnu lève ValueError."""
        with self.assertRaises(ValueError):
            editer("pdf", self.stats, os.path.join(self.dossier.name, "s.pdf"))

    def test_editer_avec_les_statistiques_du_controleur(self):
        """Le dictionnaire du contrôleur convient aux éditions (même clés)."""
        from controleur.controleur_parking import ControleurParking
        from modele.parking import Parking
        Parking._reinitialiser()
        stats = ControleurParking().statistiques()
        chemin = editer("html", stats, os.path.join(self.dossier.name, "s.html"))
        with open(chemin, encoding="utf-8") as f:
            self.assertIn("<table>", f.read())
        Parking._reinitialiser()


if __name__ == "__main__":
    unittest.main()
