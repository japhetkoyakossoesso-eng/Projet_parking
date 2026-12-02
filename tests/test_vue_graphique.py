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

    def test_partenaire_affiche_dans_l_onglet_parking(self):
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


if __name__ == "__main__":
    unittest.main()
