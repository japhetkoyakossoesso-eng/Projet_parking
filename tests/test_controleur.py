"""
Tests d'intégration du contrôleur : le use case « Se garer » de bout en bout,
sans passer par le clavier.
"""

import os
import tempfile
import unittest
from datetime import date

from controleur.controleur_parking import ControleurParking
from modele.parking import Parking


class TestControleurSeGarer(unittest.TestCase):
    """Parking de démonstration : 10 places, dont 2 grandes (A5 et B5, 6.00 m x 2.50 m)."""

    def setUp(self):
        Parking._reinitialiser()
        self.ctrl = ControleurParking()

    def tearDown(self):
        Parking._reinitialiser()

    def test_non_abonne_recoit_un_ticket(self):
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        reussi, message = self.ctrl.seGarer(client, 1)
        self.assertTrue(reussi)
        self.assertTrue(message.startswith("Ticket : "))
        self.assertEqual(self.ctrl.lieu(client), "place A1")
        self.assertIn("9", self.ctrl.panneaux()[0])

    def test_non_abonne_prend_un_abonnement_a_la_borne(self):
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.seGarer(client, 1, "espèces", self.ctrl.abonnements[0])
        self.assertEqual(self.ctrl.statut(client), "abonné")

    def test_parking_plein_pour_une_grande_voiture(self):
        for i in range(2):
            self.ctrl.seGarer(self.ctrl.nouveauClient(f"G{i}", "x", f"GG-{i}", 2.40, 5.90), 1)
        client = self.ctrl.nouveauClient("Bob", "Paris", "CD-456-EF", 2.40, 5.90)
        reussi, message = self.ctrl.seGarer(client, 2)
        self.assertFalse(reussi)
        self.assertTrue(message.startswith("Aucune place disponible pour votre véhicule"))
        self.assertEqual(self.ctrl.lieu(client), "hors du parking")

    def test_super_abonne_parking_plein_va_au_partenaire(self):
        for i in range(2):
            self.ctrl.seGarer(self.ctrl.nouveauClient(f"G{i}", "x", f"GG-{i}", 2.40, 5.90), 1)
        client = self.ctrl.nouveauClient("Sam", "Albi", "SS-111-SS", 2.40, 5.90)
        self.ctrl.sAbonner(client, self.ctrl.abonnements[1])
        reussi, message = self.ctrl.seGarer(client, 1)
        self.assertTrue(reussi)
        self.assertEqual(self.ctrl.lieu(client), "parking partenaire")
        self.assertIn("SS-111-SS est envoyée au parking partenaire", message)

    def test_message_parking_plein_partenaire(self):
        """Les 10 places sont prises : le message dit que le parking est plein."""
        for i in range(10):
            self.ctrl.seGarer(self.ctrl.nouveauClient(f"G{i}", "x", f"GG-{i}", 1.50, 3.50), 1)
        client = self.ctrl.nouveauClient("Sam", "Albi", "SS-111-SS", 1.50, 3.50)
        self.ctrl.sAbonner(client, self.ctrl.abonnements[1])
        _, message = self.ctrl.seGarer(client, 1)
        self.assertTrue(message.startswith("Parking plein : la voiture SS-111-SS"))

    def test_raison_voiture_trop_haute(self):
        client = self.ctrl.nouveauClient("Faess", "x", "FF-111-FF", 3.00, 3.00)
        self.assertIn("trop haute", self.ctrl.raisonRefus(client))

    def test_raison_voiture_trop_longue(self):
        client = self.ctrl.nouveauClient("Long", "x", "LL-111-LL", 1.50, 7.00)
        self.assertIn("trop longue", self.ctrl.raisonRefus(client))

    def test_raison_places_compatibles_occupees(self):
        for i in range(2):
            self.ctrl.seGarer(self.ctrl.nouveauClient(f"G{i}", "x", f"GG-{i}", 2.40, 5.90), 1)
        client = self.ctrl.nouveauClient("Maris", "x", "MM-111-MM", 2.30, 3.00)
        raison = self.ctrl.raisonRefus(client)
        self.assertIn("A5", raison)
        self.assertIn("B5", raison)
        reussi, message = self.ctrl.seGarer(client, 1)
        self.assertFalse(reussi)
        self.assertIn(raison, message)

    def test_pas_de_raison_si_une_place_convient(self):
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.assertIsNone(self.ctrl.raisonRefus(client))

    def test_ticket_affiche_si_pack_garantie_pris_a_la_borne(self):
        client = self.ctrl.nouveauClient("Tim", "x", "ZE-257-FG", 2.00, 4.00)
        reussi, message = self.ctrl.seGarer(client, 1, "CB", self.ctrl.abonnements[1])
        self.assertTrue(reussi)
        self.assertTrue(message.startswith("Ticket : "))

    def test_super_abonne_desabonne_recupere_voiture_au_partenaire(self):
        """Super-abonné garé au partenaire puis désabonné : il récupère sa voiture sans ticket."""
        for i in range(2):
            self.ctrl.seGarer(self.ctrl.nouveauClient(f"G{i}", "x", f"GG-{i}", 2.40, 5.90), 1)
        client = self.ctrl.nouveauClient("Sam", "Albi", "SS-111-SS", 2.40, 5.90)
        self.ctrl.sAbonner(client, self.ctrl.abonnements[1])
        self.ctrl.seGarer(client, 1)
        client.seDesabonner()
        reussi, _ = self.ctrl.sortir(client, 1)
        self.assertTrue(reussi)
        self.assertEqual(self.ctrl.lieu(client), "hors du parking")

    def test_realiser_maintenance_regare_la_voiture(self):
        """Maintenance en attente : réalisée, la voiture est regarée."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.seGarer(client, 1, "CB", self.ctrl.abonnements[0])
        self.ctrl.demanderService(client, "maintenance")
        messages = self.ctrl.realiserServices(client)
        self.assertEqual(len(messages), 1)
        self.assertEqual(self.ctrl.servicesEnAttente(client), [])
        self.assertTrue(client.maVoiture.estDansParking)

    def test_realiser_livraison_sort_la_voiture(self):
        """Livraison en attente : réalisée, la place est libérée."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.seGarer(client, 1, "CB", self.ctrl.abonnements[0])
        self.ctrl.demanderService(client, "livraison", date(2026, 12, 1), 18, "Cinéma ABC")
        self.ctrl.realiserServices(client)
        self.assertFalse(client.maVoiture.estDansParking)
        self.assertEqual(self.ctrl.servicesEnAttente(client), [])

    def test_maintenance_impossible_voiture_dehors(self):
        """Maintenance demandée mais voiture hors du parking : non réalisée."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.sAbonner(client, self.ctrl.abonnements[0])
        self.ctrl.demanderService(client, "maintenance")
        messages = self.ctrl.realiserServices(client)
        self.assertIn("impossible", messages[0])
        self.assertFalse(client.maVoiture.estDansParking)
        self.assertEqual(len(self.ctrl.servicesEnAttente(client)), 1)

    def test_voiture_deja_garee(self):
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.seGarer(client, 1)
        self.assertTrue(self.ctrl.estDejaGare(client))

    def test_partenaire_accepte_tous_les_super_abonnes(self):
        """Pack garantie : DreamPark plein (10 places), les 15 voitures suivantes vont au partenaire."""
        for i in range(25):
            client = self.ctrl.nouveauClient(f"C{i}", "Toulouse", f"AA-{i:03d}-AA", 1.50, 3.50)
            self.ctrl.sAbonner(client, self.ctrl.abonnements[1])
            reussi, _ = self.ctrl.seGarer(client, 1)
            self.assertTrue(reussi)
        self.assertEqual(self.ctrl.parking.nbPlacesLibres, 0)
        self.assertEqual(len(self.ctrl.voituresPartenaire()), 15)
        reussi, _ = self.ctrl.sortir(self.ctrl.clients[-1], 2)
        self.assertTrue(reussi)
        self.assertEqual(len(self.ctrl.voituresPartenaire()), 14)

    def test_se_desabonner(self):
        """Un abonné qui se désabonne redevient non abonné."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.sAbonner(client, self.ctrl.abonnements[0])
        reussi, _ = self.ctrl.seDesabonner(client)
        self.assertTrue(reussi)
        self.assertEqual(self.ctrl.statut(client), "non abonné")

    def test_se_desabonner_sans_abonnement(self):
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        reussi, _ = self.ctrl.seDesabonner(client)
        self.assertFalse(reussi)

    def test_plan_indique_la_voiture_garee(self):
        """Le plan donne une entrée par place, avec l'immatriculation de la voiture garée."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.seGarer(client, 1)
        plan = self.ctrl.plan()
        self.assertEqual(len(plan), 10)
        occupees = [p for p in plan if not p["estLibre"]]
        self.assertEqual(len(occupees), 1)
        self.assertEqual(occupees[0]["immat"], "AB-123-CD")
        self.assertEqual(occupees[0]["idPlace"], client.maVoiture.lieuStationnement)


class TestControleurStatistiques(unittest.TestCase):
    """Statistiques et éditions vues depuis le contrôleur."""

    def setUp(self):
        Parking._reinitialiser()
        self.ctrl = ControleurParking()
        self.dossier = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dossier.cleanup()
        Parking._reinitialiser()

    def test_statistiques_cles(self):
        """statistiques() contient toutes les clés utilisées par les éditions."""
        cles = {"nbPassages", "passagesParJour", "dureeMoyenne", "tauxOccupation",
                "clientsReguliers", "seuilRegulier", "activiteParService",
                "servicesEffectues", "passagesPartenaire", "passagesParVoiture", "places"}
        self.assertEqual(set(self.ctrl.statistiques()), cles)

    def test_statistiques_apres_entree_et_sortie(self):
        """Un client entre puis ressort : 1 passage terminé, parking vide."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        _, message = self.ctrl.seGarer(client, 1)
        self.ctrl.sortir(client, 2, message.replace("Ticket : ", ""))
        stats = self.ctrl.statistiques()
        self.assertEqual(stats["nbPassages"], 1)
        self.assertEqual(stats["tauxOccupation"], 0.0)
        self.assertIsNotNone(stats["dureeMoyenne"])
        self.assertEqual(stats["passagesParVoiture"], [("AB-123-CD", 1, 0)])

    def test_statistiques_client_regulier(self):
        """Un non abonné venu SEUIL_REGULIER fois est proposé à l'abonnement."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        for _ in range(self.ctrl.SEUIL_REGULIER):
            _, message = self.ctrl.seGarer(client, 1)
            self.ctrl.sortir(client, 1, message.replace("Ticket : ", ""))
        self.assertEqual(self.ctrl.statistiques()["clientsReguliers"], ["Alice"])

    def test_statistiques_conservees_apres_sauvegarde(self):
        """Sauvegarder puis recharger ne change pas les statistiques."""
        client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.seGarer(client, 1)
        avant = self.ctrl.statistiques()
        chemin = os.path.join(self.dossier.name, "parking.json")
        self.ctrl.sauvegarder(chemin)
        self.ctrl.charger(chemin)
        self.assertEqual(self.ctrl.statistiques(), avant)


class TestControleurInterfaceGraphique(unittest.TestCase):
    """Méthodes ajoutées au contrôleur pour l'interface graphique (Partie 4)."""

    def setUp(self):
        Parking._reinitialiser()
        self.ctrl = ControleurParking()
        self.client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)

    def tearDown(self):
        Parking._reinitialiser()

    def entrerSortir(self):
        _, message = self.ctrl.seGarer(self.client, 1)
        self.ctrl.sortir(self.client, 1, message.replace("Ticket : ", ""))

    def test_historique_client_jamais_venu(self):
        self.assertEqual(self.ctrl.historiqueClient(self.client), [])

    def test_historique_client_un_passage_termine(self):
        self.entrerSortir()
        historique = self.ctrl.historiqueClient(self.client)
        self.assertEqual(len(historique), 1)
        self.assertEqual(historique[0]["lieu"], "place A1")
        self.assertIsNotNone(historique[0]["fin"])
        self.assertFalse(historique[0]["parService"])

    def test_historique_client_voiture_encore_garee(self):
        self.ctrl.seGarer(self.client, 1)
        self.assertIsNone(self.ctrl.historiqueClient(self.client)[-1]["fin"])

    def test_historique_client_parking_partenaire(self):
        """Super-abonné trop grand pour DreamPark : son passage chez le partenaire apparaît."""
        grand = self.ctrl.nouveauClient("Sam", "Albi", "SS-111-SS", 2.90, 7.00)
        self.ctrl.sAbonner(grand, self.ctrl.abonnements[1])
        self.ctrl.seGarer(grand, 1)
        historique = self.ctrl.historiqueClient(grand)
        self.assertEqual([l["lieu"] for l in historique], ["parking partenaire"])

    def test_historique_ne_melange_pas_les_clients(self):
        bob = self.ctrl.nouveauClient("Bob", "Paris", "CD-456-EF", 1.80, 4.50)
        self.ctrl.seGarer(bob, 1)
        self.assertEqual(self.ctrl.historiqueClient(self.client), [])

    def test_nb_passages_periode_aujourd_hui(self):
        self.entrerSortir()
        self.entrerSortir()
        self.assertEqual(self.ctrl.nbPassagesPeriode(date.today(), date.today()), 2)

    def test_nb_passages_periode_sans_passage(self):
        self.entrerSortir()
        self.assertEqual(self.ctrl.nbPassagesPeriode(date(2020, 1, 1), date(2020, 1, 31)), 0)

    def test_nb_passages_periode_dates_inversees(self):
        with self.assertRaises(ValueError):
            self.ctrl.nbPassagesPeriode(date(2026, 12, 10), date(2026, 12, 1))

    def test_est_regulier_au_seuil(self):
        for _ in range(self.ctrl.SEUIL_REGULIER):
            self.entrerSortir()
        self.assertTrue(self.ctrl.estRegulier(self.client))

    def test_est_regulier_abonne_exclu(self):
        for _ in range(self.ctrl.SEUIL_REGULIER):
            self.entrerSortir()
        self.ctrl.sAbonner(self.client, self.ctrl.abonnements[0])
        self.assertFalse(self.ctrl.estRegulier(self.client))


class TestControleurModifierSupprimerClient(unittest.TestCase):
    """Modifier ou supprimer un client (Partie 4)."""

    def setUp(self):
        Parking._reinitialiser()
        self.ctrl = ControleurParking()
        self.client = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)

    def tearDown(self):
        Parking._reinitialiser()

    def entrerSortir(self):
        _, message = self.ctrl.seGarer(self.client, 1)
        self.ctrl.sortir(self.client, 1, message.replace("Ticket : ", ""))

    def test_modifier_client(self):
        reussi, _ = self.ctrl.modifierClient(self.client, "Alice Martin", "Albi")
        self.assertTrue(reussi)
        self.assertEqual((self.client.nom, self.client.adresse), ("Alice Martin", "Albi"))

    def test_modifier_client_nom_vide(self):
        reussi, _ = self.ctrl.modifierClient(self.client, "  ", "Albi")
        self.assertFalse(reussi)
        self.assertEqual(self.client.nom, "Alice")

    def test_supprimer_client(self):
        reussi, _ = self.ctrl.supprimerClient(self.client)
        self.assertTrue(reussi)
        self.assertEqual(self.ctrl.clients, [])

    def test_supprimer_client_voiture_garee(self):
        """Voiture encore dans le parking : on refuse."""
        self.ctrl.seGarer(self.client, 1)
        reussi, _ = self.ctrl.supprimerClient(self.client)
        self.assertFalse(reussi)
        self.assertIn(self.client, self.ctrl.clients)

    def test_supprimer_client_services_en_attente(self):
        self.ctrl.sAbonner(self.client, self.ctrl.abonnements[0])
        self.ctrl.demanderService(self.client, "entretien")
        reussi, _ = self.ctrl.supprimerClient(self.client)
        self.assertFalse(reussi)

    def test_supprimer_client_termine_son_abonnement(self):
        self.ctrl.sAbonner(self.client, self.ctrl.abonnements[0])
        self.ctrl.supprimerClient(self.client)
        self.assertFalse(self.client.estAbonne)

    def test_supprimer_client_garde_les_statistiques(self):
        """Les passages du client supprimé comptent toujours."""
        self.entrerSortir()
        self.ctrl.supprimerClient(self.client)
        self.assertEqual(self.ctrl.statistiques()["nbPassages"], 1)

    def test_sauvegarde_apres_suppression(self):
        """La sauvegarde garde l'historique de la voiture d'un client supprimé."""
        self.entrerSortir()
        self.ctrl.supprimerClient(self.client)
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "parking.json")
            self.assertTrue(self.ctrl.sauvegarder(chemin)[0])
            self.assertTrue(self.ctrl.charger(chemin)[0])
        self.assertEqual(self.ctrl.clients, [])
        self.assertEqual(self.ctrl.statistiques()["nbPassages"], 1)


if __name__ == "__main__":
    unittest.main()
