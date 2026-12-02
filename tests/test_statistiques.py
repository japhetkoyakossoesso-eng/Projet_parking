"""
Tests des statistiques du parking (Partie 3).

Méthodes testées (voir Partie3_Repartition.md) : Parking.visites, nbPassages,
passagesParJour, dureeMoyenneStationnement, tauxOccupation, historiqueVoiture,
passagesParVoiture, clientsReguliers, activiteParService, servicesEffectues.

Placement met datetime.now() dans dateDebut. Pour avoir des jours et des durées
précis, on crée le placement normalement puis on modifie ses dates à la main.
"""

import unittest
from datetime import date, datetime, timedelta

from modele.parking import Parking, Place, Placement
from modele.client import Client, Voiture, Abonnement

JOUR1 = datetime(2026, 12, 1, 9, 0)


class ContexteStatistiques(unittest.TestCase):
    """
    Contexte commun : niveau A de trois places A1, A2, A3 (2,00 m x 5,00 m),
    trois voitures V1, V2, V3 (1,80 m x 4,50 m) qui ne sont pas garées.
    """

    def setUp(self):
        Parking._reinitialiser()
        self.parking = Parking(nbNiveaux=1)
        self.places = [Place(i, "A", 5.00, 2.00) for i in (1, 2, 3)]
        for place in self.places:
            self.parking.ajouterPlace(place)
        self.v1 = Voiture("AA-111-AA", 1.80, 4.50)
        self.v2 = Voiture("BB-222-BB", 1.80, 4.50)
        self.v3 = Voiture("CC-333-CC", 1.80, 4.50)

    def tearDown(self):
        Parking._reinitialiser()

    def garer(self, voiture, place, debut, duree=None, parService=False):
        """
        Gare voiture sur place à la date debut. Si duree (en minutes) est donnée,
        la voiture repart ensuite : le placement est terminé.

        :return: le placement créé
        """
        p = Placement(voiture, place, parService)
        p.dateDebut = debut
        if duree is not None:
            p.partirPlace()
            p.dateFin = debut + timedelta(minutes=duree)
        return p


class TestNbPassages(ContexteStatistiques):
    """Tests de Parking.nbPassages(debut, fin)."""

    def test_nbPassages_parking_vide(self):
        """Aucun passage : 0."""
        self.assertEqual(self.parking.nbPassages(), 0)

    def test_nbPassages_compte_en_cours_et_termines(self):
        """Une voiture sortie et une voiture encore garée : 2 passages."""
        self.garer(self.v1, self.places[0], JOUR1, 30)
        self.garer(self.v2, self.places[1], JOUR1)
        self.assertEqual(self.parking.nbPassages(), 2)

    def test_nbPassages_entre_deux_dates(self):
        """Passages le 1er, le 5 et le 10 ; période du 1er au 5 (bornes incluses) : 2."""
        for jour, v in ((1, self.v1), (5, self.v2), (10, self.v3)):
            self.garer(v, self.places[0], datetime(2026, 12, jour, 23, 30), 10)
        self.assertEqual(self.parking.nbPassages(date(2026, 12, 1), date(2026, 12, 5)), 2)

    def test_nbPassages_borne_datetime(self):
        """Avec des bornes datetime, l'heure compte : seul le passage de 9 h est compté."""
        self.garer(self.v1, self.places[0], JOUR1, 10)
        self.garer(self.v2, self.places[1], JOUR1 + timedelta(hours=5), 10)
        self.assertEqual(self.parking.nbPassages(JOUR1, JOUR1 + timedelta(hours=1)), 1)

    def test_nbPassages_maintenance_ne_compte_pas(self):
        """Une voiture regarée après une maintenance reste un seul passage."""
        self.garer(self.v1, self.places[0], JOUR1, 60)
        self.garer(self.v1, self.places[1], JOUR1 + timedelta(minutes=60), 30, parService=True)
        self.assertEqual(self.parking.nbPassages(), 1)


class TestPassagesParJour(ContexteStatistiques):
    """Tests de Parking.passagesParJour()."""

    def test_passagesParJour(self):
        """Deux passages le même jour et un le lendemain."""
        self.garer(self.v1, self.places[0], JOUR1, 10)
        self.garer(self.v2, self.places[1], JOUR1 + timedelta(hours=2), 10)
        self.garer(self.v3, self.places[2], JOUR1 + timedelta(days=1), 10)
        self.assertEqual(self.parking.passagesParJour(),
                         {date(2026, 12, 1): 2, date(2026, 12, 2): 1})

    def test_passagesParJour_vide(self):
        """Aucun passage : dictionnaire vide."""
        self.assertEqual(self.parking.passagesParJour(), {})


class TestDureeMoyenne(ContexteStatistiques):
    """Tests de Parking.dureeMoyenneStationnement()."""

    def test_dureeMoyenne_aucun_placement_termine(self):
        """Une voiture encore garée : None."""
        self.garer(self.v1, self.places[0], JOUR1)
        self.assertIsNone(self.parking.dureeMoyenneStationnement())

    def test_dureeMoyenne_deux_placements(self):
        """Durées de 30 et 90 minutes : 60."""
        self.garer(self.v1, self.places[0], JOUR1, 30)
        self.garer(self.v2, self.places[1], JOUR1, 90)
        self.assertEqual(self.parking.dureeMoyenneStationnement(), 60.0)

    def test_dureeMoyenne_ignore_en_cours(self):
        """Un passage terminé (30 min) et un en cours : 30."""
        self.garer(self.v1, self.places[0], JOUR1, 30)
        self.garer(self.v2, self.places[1], JOUR1)
        self.assertEqual(self.parking.dureeMoyenneStationnement(), 30.0)

    def test_dureeMoyenne_visite_avec_maintenance(self):
        """60 min, maintenance, puis 30 min sur une autre place : une visite de 90 min."""
        self.garer(self.v1, self.places[0], JOUR1, 60)
        self.garer(self.v1, self.places[1], JOUR1 + timedelta(minutes=60), 30, parService=True)
        self.assertEqual(self.parking.dureeMoyenneStationnement(), 90.0)


class TestTauxOccupation(ContexteStatistiques):
    """Tests de Parking.tauxOccupation()."""

    def test_tauxOccupation_vide(self):
        """Aucune voiture : 0."""
        self.assertEqual(self.parking.tauxOccupation(), 0.0)

    def test_tauxOccupation_plein(self):
        """Trois voitures sur trois places : 1."""
        for v, place in zip((self.v1, self.v2, self.v3), self.places):
            self.garer(v, place, JOUR1)
        self.assertEqual(self.parking.tauxOccupation(), 1.0)

    def test_tauxOccupation_partiel(self):
        """Une voiture sur trois places : 1/3."""
        self.garer(self.v1, self.places[0], JOUR1)
        self.assertAlmostEqual(self.parking.tauxOccupation(), 1 / 3)

    def test_tauxOccupation_voiture_sortie(self):
        """Une voiture garée puis sortie ne compte plus : 0."""
        self.garer(self.v1, self.places[0], JOUR1, 30)
        self.assertEqual(self.parking.tauxOccupation(), 0.0)

    def test_tauxOccupation_sans_place(self):
        """Parking sans aucune place : 0 (pas de division par zéro)."""
        Parking._reinitialiser()
        self.assertEqual(Parking(nbNiveaux=1).tauxOccupation(), 0.0)


class TestHistoriqueVoiture(ContexteStatistiques):
    """Tests de Parking.historiqueVoiture(immat) et passagesParVoiture()."""

    def test_historiqueVoiture_ordre(self):
        """Entrer, sortir, entrer : 2 placements, le plus ancien d'abord."""
        p1 = self.garer(self.v1, self.places[2], JOUR1, 30)
        p2 = self.garer(self.v1, self.places[0], JOUR1 + timedelta(days=1))
        self.assertEqual(self.parking.historiqueVoiture("AA-111-AA"), [p1, p2])

    def test_historiqueVoiture_inconnue(self):
        """Plaque jamais vue : liste vide."""
        self.assertEqual(self.parking.historiqueVoiture("ZZ-999-ZZ"), [])

    def test_passagesParVoiture_trie(self):
        """V2 vient deux fois, V1 une fois : V2 en premier."""
        self.garer(self.v1, self.places[0], JOUR1, 10)
        self.garer(self.v2, self.places[1], JOUR1, 10)
        self.garer(self.v2, self.places[1], JOUR1 + timedelta(days=1), 10)
        self.assertEqual(self.parking.passagesParVoiture(),
                         [("BB-222-BB", 2, 0), ("AA-111-AA", 1, 0)])

    def test_passagesParVoiture_compte_le_partenaire(self):
        """Une voiture garée au parking partenaire a une trace de passage."""
        self.parking.monPartenaire.accueillir(self.v3)
        self.assertEqual(self.parking.passagesParVoiture(), [("CC-333-CC", 0, 1)])


class TestClientsReguliers(ContexteStatistiques):
    """Tests de Parking.clientsReguliers(clients, seuil)."""

    def creerClient(self, nom, voiture, nbPassages):
        """:return: un client dont la voiture est venue nbPassages fois"""
        client = Client(nom, "Toulouse")
        client.maVoiture = voiture
        for i in range(nbPassages):
            self.garer(voiture, self.places[0], JOUR1 + timedelta(days=i), 10)
        return client

    def test_clientsReguliers_seuil_atteint(self):
        """Non abonné venu 2 fois, seuil 2 : il est dans la liste (valeur limite)."""
        client = self.creerClient("Alice", self.v1, 2)
        self.assertEqual(self.parking.clientsReguliers([client], 2), [client])

    def test_clientsReguliers_sous_le_seuil(self):
        """Venu une seule fois, seuil 2 : liste vide."""
        client = self.creerClient("Alice", self.v1, 1)
        self.assertEqual(self.parking.clientsReguliers([client], 2), [])

    def test_clientsReguliers_exclut_abonnes(self):
        """Un abonné venu 3 fois n'a pas besoin qu'on lui propose un abonnement."""
        client = self.creerClient("Bob", self.v1, 3)
        client.sAbonner(Abonnement("Mensuel", 30, False))
        self.assertEqual(self.parking.clientsReguliers([client], 2), [])

    def test_clientsReguliers_maintenance_ne_compte_pas(self):
        """Un passage suivi d'une maintenance ne fait pas 2 visites."""
        client = self.creerClient("Alice", self.v1, 1)
        self.garer(self.v1, self.places[1], JOUR1 + timedelta(hours=1), 10, parService=True)
        self.assertEqual(self.parking.clientsReguliers([client], 2), [])

    def test_clientsReguliers_seuil_invalide(self):
        """Seuil 0 : ValueError."""
        with self.assertRaises(ValueError):
            self.parking.clientsReguliers([], 0)


class TestActiviteParService(ContexteStatistiques):
    """Tests de Parking.activiteParService(clients) et servicesEffectues(clients)."""

    def setUp(self):
        """Ajoute un client abonné, propriétaire de V1."""
        super().setUp()
        self.client = Client("Alice", "Toulouse")
        self.client.maVoiture = self.v1
        self.client.sAbonner(Abonnement("Mensuel", 30, False))

    def test_activiteParService(self):
        """Deux maintenances et une livraison demandées."""
        self.client.demanderMaintenance()
        self.client.demanderMaintenance()
        self.client.demanderLivraison(date(2026, 12, 24), 10, "1 rue du Taur")
        self.assertEqual(self.parking.activiteParService([self.client]),
                         {"Maintenance": 2, "Entretien": 0, "Livraison": 1})

    def test_activiteParService_livraison_modifiee(self):
        """Une livraison modifiée par une 2e demande reste une seule livraison."""
        self.client.demanderLivraison(date(2026, 12, 24), 10, "1 rue du Taur")
        self.client.demanderLivraison(date(2026, 12, 25), 10, "1 rue du Taur")
        self.assertEqual(self.parking.activiteParService([self.client])["Livraison"], 1)

    def test_activiteParService_aucun_client(self):
        """Liste vide : les trois services à 0."""
        self.assertEqual(self.parking.activiteParService([]),
                         {"Maintenance": 0, "Entretien": 0, "Livraison": 0})

    def test_servicesEffectues(self):
        """Deux entretiens demandés, un seul réalisé."""
        self.garer(self.v1, self.places[0], JOUR1)
        self.client.demanderEntretien().effectuerEntretien()
        self.client.demanderEntretien()
        self.assertEqual(self.parking.servicesEffectues([self.client])["Entretien"], 1)
        self.assertEqual(self.parking.activiteParService([self.client])["Entretien"], 2)

    def test_entretien_regare_avec_parService(self):
        """L'entretien regare la voiture : le nouveau placement est marqué parService."""
        self.garer(self.v1, self.places[0], JOUR1)
        self.client.demanderEntretien().effectuerEntretien()
        self.assertTrue(self.v1.mesPlacements[-1].parService)
        self.assertEqual(self.client.nbFrequentations, 1)


if __name__ == "__main__":
    unittest.main()
