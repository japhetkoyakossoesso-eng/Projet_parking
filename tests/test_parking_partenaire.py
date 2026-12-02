"""
Tests de ParkingPartenaire : le parking du centre-ville utilisé pour le pack garantie.

Il est simulé comme un parking sans limite de places : il ne gère ni les places
ni leur numéro, il accepte toujours la voiture et garde la trace des passages.
"""

import unittest

from modele.client import Voiture
from modele.exceptions import VoitureDejaGareeError
from modele.parking import Parking, ParkingPartenaire, Place, Placement, PARTENAIRE


class TestParkingPartenaire(unittest.TestCase):

    def setUp(self):
        Parking._reinitialiser()
        self.partenaire = ParkingPartenaire()
        self.voiture = Voiture("AB-123-CD", 1.80, 4.50)

    def tearDown(self):
        Parking._reinitialiser()

    def test_nouveau_parking_vide(self):
        self.assertEqual(self.partenaire.nbVoitures, 0)
        self.assertFalse(self.partenaire.estPlein)

    def test_accueillir_gare_la_voiture(self):
        self.partenaire.accueillir(self.voiture)
        self.assertEqual(self.voiture.lieuStationnement, PARTENAIRE)
        self.assertFalse(self.voiture.estDansParking)  # pas dans DreamPark
        self.assertEqual(self.partenaire.voituresGarees, [self.voiture])

    def test_sans_limite_de_places(self):
        """Valeur limite : 1000 voitures, y compris très grandes, sont toutes acceptées."""
        for i in range(1000):
            self.partenaire.accueillir(Voiture(f"AA-{i:03d}-ZZ", 3.00, 12.00))
        self.assertEqual(self.partenaire.nbVoitures, 1000)
        self.assertFalse(self.partenaire.estPlein)

    def test_accueillir_voiture_deja_garee(self):
        self.partenaire.accueillir(self.voiture)
        with self.assertRaises(VoitureDejaGareeError):
            self.partenaire.accueillir(self.voiture)

    def test_accueillir_voiture_garee_dans_dreampark(self):
        Placement(self.voiture, Place(1, "A", 5.00, 2.00))
        with self.assertRaises(VoitureDejaGareeError):
            self.partenaire.accueillir(self.voiture)

    def test_rendre_termine_le_passage(self):
        stationnement = self.partenaire.accueillir(self.voiture)
        self.assertTrue(self.partenaire.rendre(self.voiture))
        self.assertIsNone(self.voiture.lieuStationnement)
        self.assertFalse(stationnement.estEnCours)
        self.assertEqual(self.partenaire.nbVoitures, 0)
        self.assertEqual(len(self.partenaire.mesStationnements), 1)  # la trace reste

    def test_rendre_voiture_absente(self):
        self.assertFalse(self.partenaire.rendre(self.voiture))

    def test_dreampark_a_un_partenaire(self):
        self.assertIsInstance(Parking().monPartenaire, ParkingPartenaire)


if __name__ == "__main__":
    unittest.main()
