"""
Tests de la persistance (point 3.2) : persistance/sauvegarde_json.py
et les méthodes sauvegarder / charger du contrôleur.

Principe : on construit un parking avec un peu de tout (voiture garée, voiture
sortie, abonné, super-abonné au parking partenaire, contrat rompu, services),
on le sauvegarde, on le recharge, et on vérifie qu'on retrouve le même état.
Les fichiers sont écrits dans un dossier temporaire, supprimé après chaque test.
"""

import json
import os
import tempfile
import unittest
from datetime import date, datetime

from controleur.controleur_parking import ControleurParking
from modele.acces import Acces, PARTENAIRE
from modele.client import Client, Abonnement
from modele.parking import Parking, Place
from persistance.sauvegarde_json import SauvegardeJSON, VERSION_FORMAT


class ContextePersistance(unittest.TestCase):
    """
    Contexte commun : parking d'un niveau (A1, A2 : 5,00 m x 2,00 m ; A3 : 4,00 m x 1,60 m),
    deux formules (« Mensuel », « Pack garantie ») et quatre clients :

    - Alice, non abonnée, garée en A1 (ticket dans self.ticketAlice) ;
    - Bob, abonné « Mensuel », venu puis reparti, avec une livraison en attente ;
    - Sam, super-abonné, garé au parking partenaire (A1 et A2 occupées, A3 trop petite) ;
    - Paul, abonné puis désabonné (contrat rompu), avec une maintenance faite, garé en A2.
    """

    def setUp(self):
        Parking._reinitialiser()
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = os.path.join(self.dossier.name, "dreampark.json")

        self.parking = Parking(nbNiveaux=1, nbPlacesParNiveau=3)
        for place in (Place(1, "A", 5.00, 2.00), Place(2, "A", 5.00, 2.00), Place(3, "A", 4.00, 1.60)):
            self.parking.ajouterPlace(place)
        self.mensuel = Abonnement("Mensuel", 30, False)
        self.pack = Abonnement("Pack garantie", 60, True)
        self.parking.addAbonnement(self.mensuel)
        self.parking.addAbonnement(self.pack)
        acces = Acces(self.parking)

        # Bob : abonné, entre puis sort, demande une livraison
        self.bob = Client("Bob", "2 allée Machado, Toulouse")
        self.bob.nouvelleVoiture("BB-222-BB", 1.70, 4.20)
        self.bob.sAbonner(self.mensuel)
        ticketBob = self.bob.entrerParking(acces)
        acces.lancerProcedureSortie(ticketBob)
        self.bob.demanderLivraison(date(2026, 12, 24), 18, "Cinéma ABC, Toulouse")

        # Alice : non abonnée, garée en A1
        self.alice = Client("Alice", "1 rue du Taur, Toulouse")
        self.alice.nouvelleVoiture("AB-123-CD", 1.80, 4.50)
        self.ticketAlice = self.alice.entrerParking(acces)

        # Paul : abonné, maintenance faite, puis désabonné ; garé en A2
        self.paul = Client("Paul", "5 place du Capitole, Toulouse")
        self.paul.nouvelleVoiture("PP-333-PP", 1.90, 4.80)
        self.paul.sAbonner(self.mensuel)
        self.paul.entrerParking(acces)
        self.paul.demanderMaintenance().effectuerMaintenance()
        self.paul.seDesabonner()

        # Sam : super-abonné, parking plein pour lui → parking partenaire
        self.sam = Client("Sam", "Albi")
        self.sam.nouvelleVoiture("SS-111-SS", 1.95, 4.90)
        self.sam.sAbonner(self.pack)
        self.sam.entrerParking(acces)

        self.clients = [self.alice, self.bob, self.paul, self.sam]

    def tearDown(self):
        Parking._reinitialiser()
        self.dossier.cleanup()

    def sauvegarderEtRecharger(self):
        """Sauvegarde le contexte puis le recharge. :return: (parking, clients) rechargés"""
        SauvegardeJSON().sauvegarder(self.parking, self.clients, self.chemin)
        return SauvegardeJSON().charger(self.chemin)


class TestSauvegarder(ContextePersistance):
    """Tests de SauvegardeJSON.sauvegarder."""

    def test_sauvegarder_cree_un_fichier_json(self):
        """Le fichier existe, se relit avec json et porte le numéro de version."""
        resultat = SauvegardeJSON().sauvegarder(self.parking, self.clients, self.chemin)
        self.assertEqual(resultat, self.chemin)
        with open(self.chemin, encoding="utf-8") as f:
            donnees = json.load(f)
        self.assertEqual(donnees["version"], VERSION_FORMAT)
        self.assertEqual(len(donnees["places"]), 3)
        self.assertEqual(len(donnees["clients"]), 4)

    def test_sauvegarder_cree_les_dossiers_manquants(self):
        chemin = os.path.join(self.dossier.name, "archives", "2026", "dreampark.json")
        SauvegardeJSON().sauvegarder(self.parking, self.clients, chemin)
        self.assertTrue(os.path.isfile(chemin))

    def test_sauvegarder_ne_laisse_pas_de_fichier_temporaire(self):
        SauvegardeJSON().sauvegarder(self.parking, self.clients, self.chemin)
        self.assertEqual(os.listdir(self.dossier.name), ["dreampark.json"])

    def test_sauvegarder_remplace_l_ancienne_sauvegarde(self):
        SauvegardeJSON().sauvegarder(self.parking, [], self.chemin)
        SauvegardeJSON().sauvegarder(self.parking, self.clients, self.chemin)
        _, clients = SauvegardeJSON().charger(self.chemin)
        self.assertEqual(len(clients), 4)

    def test_sauvegarder_dossier_impossible(self):
        """Écrire dans un dossier qui est en fait un fichier : OSError."""
        chemin = os.path.join(self.chemin, "impossible.json")
        open(self.chemin, "w").close()
        with self.assertRaises(OSError):
            SauvegardeJSON().sauvegarder(self.parking, self.clients, chemin)


class TestCharger(ContextePersistance):
    """Tests de SauvegardeJSON.charger : on retrouve tout l'état du parking."""

    def test_charger_cree_une_nouvelle_instance_de_parking(self):
        """Le parking chargé est un nouvel objet, et c'est lui que renvoie Parking()."""
        parking, _ = self.sauvegarderEtRecharger()
        self.assertIsNot(parking, self.parking)
        self.assertIs(Parking(), parking)

    def test_charger_niveaux(self):
        parking, _ = self.sauvegarderEtRecharger()
        self.assertEqual(parking.nbNiveaux, 1)
        self.assertEqual(parking.nbPlacesParNiveau, 3)

    def test_charger_places_et_dimensions(self):
        parking, _ = self.sauvegarderEtRecharger()
        self.assertEqual([(p.idPlace, p.longueur, p.hauteur) for p in parking.mesPlaces],
                         [("A1", 5.00, 2.00), ("A2", 5.00, 2.00), ("A3", 4.00, 1.60)])

    def test_charger_places_libres_et_occupees(self):
        """A1 (Alice) et A2 (Paul) occupées, A3 libre : comme avant la sauvegarde."""
        parking, _ = self.sauvegarderEtRecharger()
        self.assertEqual([p.estLibre for p in parking.mesPlaces], [False, False, True])
        self.assertEqual(parking.nbPlacesLibres, 1)

    def test_charger_abonnements(self):
        parking, _ = self.sauvegarderEtRecharger()
        self.assertEqual([(ab.libelle, ab.prix, ab.estPackGar) for ab in parking.mesAbonnements],
                         [("Mensuel", 30, False), ("Pack garantie", 60, True)])

    def test_charger_clients_et_voitures(self):
        _, clients = self.sauvegarderEtRecharger()
        self.assertEqual([(c.nom, c.adresse, c.maVoiture.immatriculation) for c in clients],
                         [(c.nom, c.adresse, c.maVoiture.immatriculation) for c in self.clients])
        alice = clients[0]
        self.assertEqual((alice.maVoiture.hauteur, alice.maVoiture.longueur), (1.80, 4.50))

    def test_charger_statuts_des_clients(self):
        """Alice non abonnée, Bob abonné, Paul désabonné, Sam super-abonné."""
        _, clients = self.sauvegarderEtRecharger()
        alice, bob, paul, sam = clients
        self.assertFalse(alice.estAbonne)
        self.assertTrue(bob.estAbonne)
        self.assertFalse(bob.estSuperAbonne)
        self.assertFalse(paul.estAbonne)
        self.assertTrue(sam.estSuperAbonne)

    def test_charger_contrats_et_leurs_dates(self):
        """Le contrat rompu de Paul garde ses dates exactes."""
        _, clients = self.sauvegarderEtRecharger()
        contrat = clients[2].mesContrats[0]
        self.assertEqual(contrat.dateDebut, self.paul.mesContrats[0].dateDebut)
        self.assertEqual(contrat.dateFin, self.paul.mesContrats[0].dateFin)
        self.assertFalse(contrat.estEnCours)

    def test_charger_contrats_rattaches_aux_formules(self):
        """Les contrats pointent vers les formules du parking chargé (mêmes objets)."""
        parking, clients = self.sauvegarderEtRecharger()
        self.assertIs(clients[1].monAbonnement, parking.mesAbonnements[0])
        self.assertIn(clients[1].mesContrats[0], parking.mesAbonnements[0].mesContrats)

    def test_charger_lieu_des_voitures(self):
        _, clients = self.sauvegarderEtRecharger()
        alice, bob, paul, sam = clients
        self.assertEqual(alice.maVoiture.lieuStationnement, "A1")
        self.assertTrue(alice.maVoiture.estDansParking)
        self.assertIsNone(bob.maVoiture.lieuStationnement)
        self.assertFalse(bob.maVoiture.estDansParking)
        self.assertEqual(paul.maVoiture.lieuStationnement, "A2")
        self.assertEqual(sam.maVoiture.lieuStationnement, PARTENAIRE)
        self.assertFalse(sam.maVoiture.estDansParking)

    def test_charger_historique_des_passages(self):
        """Même nombre de passages, mêmes dates, mêmes passages en cours."""
        parking, _ = self.sauvegarderEtRecharger()
        avant = sorted((p.voiture.immatriculation, p.place.idPlace, p.dateDebut, p.dateFin)
                       for p in self.parking.historiquePassages())
        apres = sorted((p.voiture.immatriculation, p.place.idPlace, p.dateDebut, p.dateFin)
                       for p in parking.historiquePassages())
        self.assertEqual(apres, avant)
        self.assertEqual(len(apres), 4)  # Bob, Alice, Paul avant et après sa maintenance

    def test_charger_nbFrequentations(self):
        _, clients = self.sauvegarderEtRecharger()
        self.assertEqual([c.nbFrequentations for c in clients], [1, 1, 1, 0])

    def test_charger_conserve_parService(self):
        parking, _ = self.sauvegarderEtRecharger()
        self.assertEqual(sorted(p.parService for p in parking.historiquePassages()),
                         [False, False, False, True])

    def test_charger_services(self):
        """Maintenance faite de Paul, livraison en attente de Bob, avec tous leurs champs."""
        parking, clients = self.sauvegarderEtRecharger()
        bob, paul = clients[1], clients[2]
        maintenance = paul.mesServices[0]
        self.assertEqual(type(maintenance).__name__, "Maintenance")
        self.assertTrue(maintenance.estEffectue)
        self.assertEqual(maintenance.rapport, self.paul.mesServices[0].rapport)
        livraison = bob.mesServices[0]
        self.assertEqual(type(livraison).__name__, "Livraison")
        self.assertFalse(livraison.estEffectue)
        self.assertEqual((livraison.dateLivraison, livraison.heure, livraison.adresse),
                         (date(2026, 12, 24), 18, "Cinéma ABC, Toulouse"))
        self.assertIs(livraison.voiture, bob.maVoiture)
        self.assertIs(livraison.voiturier, parking.mesVoituriers[0])
        self.assertIn(livraison, parking.mesVoituriers[0].mesLivraisons)

    def test_charger_statistiques_identiques(self):
        parking, clients = self.sauvegarderEtRecharger()
        self.assertEqual(parking.nbPassages(), self.parking.nbPassages())
        self.assertEqual(parking.dureeMoyenneStationnement(), self.parking.dureeMoyenneStationnement())
        self.assertEqual(parking.activiteParService(clients), self.parking.activiteParService(self.clients))

    def test_sauvegarder_deux_fois_donne_le_meme_contenu(self):
        """Sauvegarder, recharger, resauvegarder : même contenu (hors date de sauvegarde)."""
        sauvegarde = SauvegardeJSON()
        avant = sauvegarde.versDict(self.parking, self.clients)
        parking, clients = sauvegarde.depuisDict(json.loads(json.dumps(avant)))
        apres = sauvegarde.versDict(parking, clients)
        del avant["dateSauvegarde"], apres["dateSauvegarde"]
        self.assertEqual(apres, avant)

    def test_parking_charge_continue_de_fonctionner(self):
        """Après chargement, Alice sort avec son ancien ticket et une voiture peut entrer en A3."""
        parking, clients = self.sauvegarderEtRecharger()
        acces = Acces(parking)
        self.assertIs(acces.lancerProcedureSortie(self.ticketAlice), clients[0].maVoiture)
        self.assertTrue(parking.getPlace("A1").estLibre)
        nouveau = Client("Zoé", "Muret")
        nouveau.nouvelleVoiture("ZZ-999-ZZ", 1.50, 3.80)
        nouveau.entrerParking(acces)
        self.assertEqual(nouveau.maVoiture.lieuStationnement, "A1")

    def test_charger_parking_partenaire(self):
        """La voiture de Sam est retrouvée dans le parking partenaire, et elle peut en sortir."""
        parking, clients = self.sauvegarderEtRecharger()
        sam = clients[3]
        self.assertEqual(parking.monPartenaire.voituresGarees, [sam.maVoiture])
        self.assertEqual(parking.monPartenaire.mesStationnements[0].dateDebut,
                         self.parking.monPartenaire.mesStationnements[0].dateDebut)
        self.assertIs(Acces(parking).lancerProcedureSortieSuperAbonne(sam), sam.maVoiture)
        self.assertEqual(parking.monPartenaire.nbVoitures, 0)

    def test_charger_ancienne_sauvegarde_sans_partenaire(self):
        """Sauvegarde faite avant le parking partenaire : il est déduit du lieu des voitures."""
        donnees = SauvegardeJSON().versDict(self.parking, self.clients)
        del donnees["partenaire"]
        parking, clients = SauvegardeJSON().depuisDict(donnees)
        self.assertEqual(parking.monPartenaire.voituresGarees, [clients[3].maVoiture])

    def test_charger_parking_sans_client(self):
        """Valeur limite : parking neuf, aucun client ni passage."""
        Parking._reinitialiser()
        vide = Parking(nbNiveaux=2, nbPlacesParNiveau=0)
        SauvegardeJSON().sauvegarder(vide, [], self.chemin)
        parking, clients = SauvegardeJSON().charger(self.chemin)
        self.assertEqual((parking.nbNiveaux, parking.mesPlaces, clients), (2, [], []))


class TestChargerFichierInvalide(ContextePersistance):
    """Fichiers absents ou abîmés : erreur claire, et le parking en cours ne change pas."""

    def ecrire(self, texte):
        with open(self.chemin, "w", encoding="utf-8") as f:
            f.write(texte)

    def test_charger_fichier_inexistant(self):
        with self.assertRaises(FileNotFoundError):
            SauvegardeJSON().charger(os.path.join(self.dossier.name, "absent.json"))

    def test_charger_fichier_qui_n_est_pas_du_json(self):
        self.ecrire("ceci n'est pas du JSON")
        with self.assertRaises(ValueError):
            SauvegardeJSON().charger(self.chemin)

    def test_charger_version_inconnue(self):
        self.ecrire(json.dumps({"version": 999}))
        with self.assertRaises(ValueError):
            SauvegardeJSON().charger(self.chemin)

    def test_charger_donnees_incoherentes_garde_le_parking_en_cours(self):
        """Un passage sur une place inconnue : ValueError, et Parking() reste l'ancien parking."""
        donnees = SauvegardeJSON().versDict(self.parking, self.clients)
        donnees["placements"][0]["place"] = "Z9"
        self.ecrire(json.dumps(donnees))
        with self.assertRaises(ValueError):
            SauvegardeJSON().charger(self.chemin)
        self.assertIs(Parking(), self.parking)

    def test_charger_champ_manquant(self):
        donnees = SauvegardeJSON().versDict(self.parking, self.clients)
        del donnees["clients"][0]["nom"]
        self.ecrire(json.dumps(donnees))
        with self.assertRaises(ValueError):
            SauvegardeJSON().charger(self.chemin)


class TestControleurPersistance(unittest.TestCase):
    """Sauvegarder et charger depuis le contrôleur (ce qu'utilise le menu)."""

    def setUp(self):
        Parking._reinitialiser()
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = os.path.join(self.dossier.name, "dreampark.json")
        self.ctrl = ControleurParking()
        self.alice = self.ctrl.nouveauClient("Alice", "Toulouse", "AB-123-CD", 1.80, 4.50)
        self.ctrl.seGarer(self.alice, 1, "CB", self.ctrl.abonnements[0])

    def tearDown(self):
        Parking._reinitialiser()
        self.dossier.cleanup()

    def test_sauvegarder_puis_charger_dans_un_nouveau_controleur(self):
        """Comme si on relançait l'application : on retrouve Alice, garée et abonnée."""
        reussi, _ = self.ctrl.sauvegarder(self.chemin)
        self.assertTrue(reussi)
        Parking._reinitialiser()
        autre = ControleurParking()
        reussi, message = autre.charger(self.chemin)
        self.assertTrue(reussi)
        self.assertIn("1 client", message)
        alice = autre.getClient(1)
        self.assertEqual(alice.nom, "Alice")
        self.assertEqual(autre.lieu(alice), "place A1")
        self.assertEqual(autre.statut(alice), "abonné")
        self.assertIn("9", autre.panneaux()[0])

    def test_charger_met_a_jour_abonnements_et_acces(self):
        self.ctrl.sauvegarder(self.chemin)
        self.ctrl.charger(self.chemin)
        self.assertIs(self.ctrl.abonnements[0], self.ctrl.parking.mesAbonnements[0])
        self.assertIs(self.ctrl.acces[0].monParking, self.ctrl.parking)

    def test_charger_fichier_absent(self):
        reussi, message = self.ctrl.charger(os.path.join(self.dossier.name, "absent.json"))
        self.assertFalse(reussi)
        self.assertIn("introuvable", message)
        self.assertEqual(self.ctrl.clients, [self.alice])

    def test_charger_fichier_abime(self):
        with open(self.chemin, "w") as f:
            f.write("{")
        reussi, message = self.ctrl.charger(self.chemin)
        self.assertFalse(reussi)
        self.assertIn("illisible", message)
        self.assertEqual(self.ctrl.clients, [self.alice])

    def test_nom_sauvegarde_datee(self):
        nom = self.ctrl.nomSauvegardeDatee()
        self.assertTrue(nom.startswith(os.path.join("sauvegardes", "dreampark_")))
        self.assertTrue(nom.endswith(".json"))

    def test_liste_sauvegardes(self):
        """Les fichiers .json du dossier, triés ; les autres fichiers sont ignorés."""
        self.ctrl.DOSSIER_SAUVEGARDES = self.dossier.name
        self.assertEqual(self.ctrl.listeSauvegardes(), [])
        for nom in ("b.json", "a.json", "notes.txt"):
            open(os.path.join(self.dossier.name, nom), "w").close()
        self.assertEqual([os.path.basename(f) for f in self.ctrl.listeSauvegardes()],
                         ["a.json", "b.json"])


if __name__ == "__main__":
    unittest.main()
