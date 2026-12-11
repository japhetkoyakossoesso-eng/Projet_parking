"""
Tests de la vue graphique : on remplit les champs et on clique sur les boutons
par programme, puis on vérifie ce qui est affiché.

Ces tests sont ignorés si Tkinter n'est pas installé ou s'il n'y a pas d'écran.
"""

import os
import tempfile
import unittest
from unittest import mock

from controleur.controleur_parking import ControleurParking
from modele.parking import Parking

try:
    import tkinter
    _racine = tkinter.Tk()
    _racine.destroy()
    TK_DISPONIBLE = True
except Exception:
    TK_DISPONIBLE = False


@unittest.skipUnless(TK_DISPONIBLE, "Tkinter ou écran indisponible")
class TestVueGraphique(unittest.TestCase):

    def setUp(self):
        from vue.vue_graphique import VueGraphique
        Parking._reinitialiser()
        self.racine = tkinter.Tk()
        self.racine.withdraw()
        self.ctrl = ControleurParking()
        self.vue = VueGraphique(self.ctrl, self.racine)

    def tearDown(self):
        self.racine.destroy()
        Parking._reinitialiser()

    def creerClient(self, nom="Alice", immat="AB-123-CD", hauteur="1.80", longueur="4.50"):
        valeurs = {"nom": nom, "adresse": "Toulouse", "immat": immat,
                   "hauteur": hauteur, "longueur": longueur}
        for cle, champ in self.vue.champsClient.items():
            champ.insert(0, valeurs[cle])
        self.vue.nouveauClient()
        return self.ctrl.clients[-1] if self.ctrl.clients else None

    def texteJournal(self):
        return self.vue.texteJournal.get("1.0", "end")

    def test_creer_client_le_selectionne(self):
        client = self.creerClient()
        self.assertIs(self.vue.clientSelectionne(), client)
        self.assertEqual(len(self.vue.tableClients.get_children()), 1)

    def test_creer_client_hauteur_invalide(self):
        with mock.patch("vue.vue_graphique.messagebox.showwarning") as alerte:
            self.creerClient(hauteur="grand")
        alerte.assert_called_once()
        self.assertEqual(self.ctrl.clients, [])

    def test_se_garer_puis_reprendre_avec_le_ticket(self):
        """Non abonné : la borne demande le paiement, le ticket est délivré puis rendu."""
        client = self.creerClient()
        borne = mock.Mock(resultat=("espèces", None))
        with mock.patch("vue.vue_graphique.BorneDialogue", return_value=borne):
            self.vue.seGarer()
        self.assertTrue(client.maVoiture.estDansParking)
        self.assertNotEqual(self.vue.varTicket.get(), "")
        self.assertEqual(self.vue.panneaux[0].cget("text"), "9 place(s) disponible(s)")
        self.vue.sortir()
        self.assertFalse(client.maVoiture.estDansParking)

    def test_borne_annulee_ne_gare_pas(self):
        client = self.creerClient()
        with mock.patch("vue.vue_graphique.BorneDialogue", return_value=mock.Mock(resultat=None)):
            self.vue.seGarer()
        self.assertFalse(client.maVoiture.estDansParking)

    def test_abonnement_et_service(self):
        client = self.creerClient()
        self.vue.choixFormule.current(1)  # pack garantie
        self.vue.sAbonner()
        self.assertEqual(self.ctrl.statut(client), "super abonné")
        self.vue.varService.set("entretien")
        self.vue.demanderService()
        self.assertEqual(self.vue.listeServices.size(), 1)

    def test_partenaire_affiche_dans_la_page_parking(self):
        """Pack garantie et DreamPark trop petit pour la voiture : elle apparaît chez le partenaire."""
        client = self.creerClient(hauteur="2.90", longueur="7.00")
        self.vue.choixFormule.current(1)
        self.vue.sAbonner()
        self.vue.seGarer()
        self.assertEqual(self.vue.labelPartenaire.cget("text"), "1 voiture(s) garée(s) : AB-123-CD")
        self.vue.sortir()
        self.assertEqual(self.ctrl.lieu(client), "hors du parking")

    def test_sauvegarder_puis_charger(self):
        self.creerClient()
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "test.json")
            with mock.patch("vue.vue_graphique.filedialog.asksaveasfilename", return_value=chemin):
                self.vue.sauvegarderSous()
            self.assertTrue(os.path.exists(chemin))
            with mock.patch("vue.vue_graphique.filedialog.askopenfilename", return_value=chemin), \
                    mock.patch("vue.vue_graphique.messagebox.askyesno", return_value=True):
                self.vue.charger()
        self.assertEqual(len(self.vue.ctrl.clients), 1)
        self.assertIn("Parking chargé", self.texteJournal())

    def entrerEtSortir(self):
        """Non abonné qui paie en CB, se gare puis reprend sa voiture."""
        with mock.patch("vue.vue_graphique.BorneDialogue", return_value=mock.Mock(resultat=("CB", None))):
            self.vue.seGarer()
        self.vue.sortir()

    def test_historique_du_client_selectionne(self):
        self.creerClient()
        self.entrerEtSortir()
        lignes = self.vue.tableHistorique.get_children()
        self.assertEqual(len(lignes), 1)
        self.assertEqual(self.vue.tableHistorique.item(lignes[0])["values"][0], "place A1")

    def test_historique_change_avec_le_client(self):
        self.creerClient()
        self.entrerEtSortir()
        self.creerClient("Bob", "CD-456-EF")  # Bob devient le client sélectionné
        self.assertEqual(self.vue.tableHistorique.get_children(), ())

    def test_client_regulier_en_orange(self):
        self.creerClient()
        for _ in range(self.ctrl.SEUIL_REGULIER):
            self.entrerEtSortir()
        ligne = self.vue.tableClients.item("0")
        self.assertIn("regulier", ligne["tags"])
        self.assertIn("régulier", ligne["values"][2])

    def test_compter_passages_periode(self):
        self.creerClient()
        self.entrerEtSortir()
        self.vue.compterPassages()  # par défaut : aujourd'hui
        self.assertEqual(self.vue.labelPeriode.cget("text"), "1 passage(s)")

    def test_compter_passages_date_invalide(self):
        self.vue.champDebut.delete(0, "end")
        self.vue.champDebut.insert(0, "32/13/2026")
        self.vue.compterPassages()
        self.assertIn("Date invalide", self.vue.labelPeriode.cget("text"))

    def test_compter_passages_dates_inversees(self):
        self.vue.champFin.delete(0, "end")
        self.vue.champFin.insert(0, "01/01/2020")
        self.vue.compterPassages()
        self.assertIn("après", self.vue.labelPeriode.cget("text"))

    def test_modifier_livraison(self):
        client = self.creerClient()
        self.vue.choixFormule.current(0)
        self.vue.sAbonner()
        self.vue.varService.set("livraison")
        self.vue.champAdresse.insert(0, "Gare Matabiau")
        self.vue.demanderService()
        self.vue.champAdresse.delete(0, "end")
        self.vue.champAdresse.insert(0, "Capitole")
        self.vue.modifierLivraison()
        self.assertEqual(self.ctrl.servicesEnAttente(client)[0].adresse, "Capitole")

    def test_realiser_les_services(self):
        client = self.creerClient()
        self.vue.choixFormule.current(0)
        self.vue.sAbonner()
        self.vue.seGarer()  # abonné : pas de fenêtre de borne
        self.vue.varService.set("maintenance")
        self.vue.demanderService()
        self.vue.realiserServices()
        self.assertEqual(self.vue.listeServices.size(), 0)
        self.assertTrue(client.maVoiture.estDansParking)

    def test_se_desabonner(self):
        client = self.creerClient()
        self.vue.choixFormule.current(0)
        self.vue.sAbonner()
        self.vue.seDesabonner()
        self.assertEqual(self.ctrl.statut(client), "non abonné")

    def test_action_sans_client_previent(self):
        with mock.patch("vue.vue_graphique.messagebox.showwarning") as alerte:
            self.vue.seGarer()
        alerte.assert_called_once()

    def test_editer_statistiques_html(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "stats.html")
            with mock.patch("vue.vue_graphique.filedialog.asksaveasfilename", return_value=chemin):
                self.vue.editerStatistiques("html", ".html")
            self.assertTrue(os.path.exists(chemin))
        self.assertIn("Fichier créé", self.texteJournal())

    def test_menu_change_de_page(self):
        self.vue.afficherPage("Statistiques")
        self.assertEqual(self.vue.titrePage.cget("text"), "Statistiques")
        self.assertEqual(self.vue.pageActive, "Statistiques")

    def test_chiffres_cles_apres_une_entree(self):
        self.creerClient()
        with mock.patch("vue.vue_graphique.BorneDialogue", return_value=mock.Mock(resultat=("CB", None))):
            self.vue.seGarer()
        self.assertEqual(self.vue.kpiLibres.cget("text"), "9 / 10")
        self.assertEqual(self.vue.kpiOccupation.cget("text"), "10 %")
        self.assertEqual(self.vue.badgeStatut.cget("text"), "non abonné")


    def test_modifier_client(self):
        client = self.creerClient()
        with mock.patch("vue.vue_graphique.simpledialog.askstring", side_effect=["Alice Martin", "Albi"]):
            self.vue.modifierClient()
        self.assertEqual(client.nom, "Alice Martin")
        self.assertEqual(self.vue.tableClients.item("0")["values"][0], "Alice Martin")

    def test_modifier_client_annule(self):
        client = self.creerClient()
        with mock.patch("vue.vue_graphique.simpledialog.askstring", return_value=None):
            self.vue.modifierClient()
        self.assertEqual(client.nom, "Alice")

    def test_supprimer_client(self):
        self.creerClient()
        with mock.patch("vue.vue_graphique.messagebox.askyesno", return_value=True):
            self.vue.supprimerClient()
        self.assertEqual(self.ctrl.clients, [])
        self.assertEqual(self.vue.tableClients.get_children(), ())

    def test_supprimer_client_refuse_si_garee(self):
        self.creerClient()
        with mock.patch("vue.vue_graphique.BorneDialogue", return_value=mock.Mock(resultat=("CB", None))):
            self.vue.seGarer()
        with mock.patch("vue.vue_graphique.messagebox.askyesno", return_value=True):
            self.vue.supprimerClient()
        self.assertEqual(len(self.ctrl.clients), 1)
        self.assertIn("encore garée", self.texteJournal())


if __name__ == "__main__":
    unittest.main()
