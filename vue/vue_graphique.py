"""
Vue graphique de l'application (Tkinter).

Comme la vue console, elle ne contient aucune règle métier : elle lit ce que
l'utilisateur saisit, appelle le contrôleur, puis affiche le résultat.

Organisation de la fenêtre :
- en haut, le client sélectionné (utilisé par toutes les actions) ;
- au centre, un onglet par groupe de fonctionnalités ;
- en bas, le journal des messages renvoyés par le contrôleur.
"""

import os
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog

from vue.edition import EditionTexte

VERT = "#2e7d32"
ROUGE = "#c62828"
GRIS = "#555555"
ORANGE = "#e65100"


class VueGraphique:
    """Fenêtre principale de DreamPark. Toutes les actions passent par le contrôleur."""

    def __init__(self, ctrl, racine=None):
        """
        Construit la fenêtre.

        :param ctrl: le contrôleur (ControleurParking)
        :param racine: la fenêtre Tk à utiliser ; par défaut, une nouvelle fenêtre
        """
        self.ctrl = ctrl
        self.racine = racine or tk.Tk()
        self.racine.title("DreamPark : gestion du parking")
        self.racine.geometry("1050x720")
        self.racine.minsize(900, 600)
        self.cheminSauvegarde = None
        # derniers tickets délivrés, par immatriculation, pour préremplir la sortie
        self.tickets = {}

        self.__creerMenu()
        self.__creerBandeauClient()
        onglets = ttk.Notebook(self.racine)
        onglets.pack(fill="both", expand=True, padx=8, pady=4)
        self.onglets = onglets
        self.__creerOngletParking(onglets)
        self.__creerOngletClients(onglets)
        self.__creerOngletEntreeSortie(onglets)
        self.__creerOngletServices(onglets)
        self.__creerOngletStatistiques(onglets)
        self.__creerJournal()
        self.rafraichir()
        self.journal("Bienvenue dans DreamPark. Commencez par créer un client (onglet « Clients »).")

    def lancer(self):
        """Affiche la fenêtre et attend les actions de l'utilisateur."""
        self.racine.mainloop()

    # Construction de la fenêtre

    def __creerMenu(self):
        """Menu Fichier : sauvegarde, chargement, quitter."""
        barre = tk.Menu(self.racine)
        fichier = tk.Menu(barre, tearoff=False)
        fichier.add_command(label="Sauvegarder", accelerator="Ctrl+S", command=self.sauvegarder)
        fichier.add_command(label="Sauvegarder sous...", command=self.sauvegarderSous)
        fichier.add_command(label="Charger une sauvegarde...", accelerator="Ctrl+O",
                            command=self.charger)
        fichier.add_separator()
        fichier.add_command(label="Quitter", command=self.racine.destroy)
        barre.add_cascade(label="Fichier", menu=fichier)
        self.racine.config(menu=barre)
        self.racine.bind("<Control-s>", lambda e: self.sauvegarder())
        self.racine.bind("<Control-o>", lambda e: self.charger())

    def __creerBandeauClient(self):
        """Choix du client sur lequel portent les actions."""
        cadre = ttk.Frame(self.racine)
        cadre.pack(fill="x", padx=8, pady=(8, 0))
        ttk.Label(cadre, text="Client sélectionné :", font=("TkDefaultFont", 10, "bold")).pack(side="left")
        self.varClient = tk.StringVar()
        self.choixClient = ttk.Combobox(cadre, textvariable=self.varClient, state="readonly", width=35)
        self.choixClient.pack(side="left", padx=6)
        self.choixClient.bind("<<ComboboxSelected>>", lambda e: self.rafraichir())
        self.infoClient = ttk.Label(cadre, text="")
        self.infoClient.pack(side="left", padx=6)

    def __creerOngletParking(self, onglets):
        """Panneaux d'affichage des deux accès et plan des places."""
        onglet = ttk.Frame(onglets, padding=8)
        onglets.add(onglet, text="Parking")

        panneaux = ttk.Frame(onglet)
        panneaux.pack(fill="x")
        self.panneaux = []
        for numero in (1, 2):
            cadre = ttk.LabelFrame(panneaux, text=f"Panneau de l'accès {numero}", padding=6)
            cadre.pack(side="left", fill="x", expand=True, padx=4)
            texte = tk.Label(cadre, text="", bg="black", fg="#7CFC00",
                             font=("Courier", 14, "bold"), padx=10, pady=6)
            texte.pack(fill="x")
            self.panneaux.append(texte)

        cadrePartenaire = ttk.LabelFrame(onglet, text="Parking partenaire (pack garantie, "
                                                       "sans limite de places)", padding=6)
        cadrePartenaire.pack(side="bottom", fill="x")
        self.labelPartenaire = ttk.Label(cadrePartenaire, text="", wraplength=950)
        self.labelPartenaire.pack(anchor="w")

        cadrePlan = ttk.LabelFrame(onglet, text="Plan du parking (vert : libre, rouge : occupée)",
                                   padding=6)
        cadrePlan.pack(fill="both", expand=True, pady=8)
        self.plan = tk.Canvas(cadrePlan, bg="white", highlightthickness=0)
        self.plan.pack(fill="both", expand=True)
        self.plan.bind("<Configure>", lambda e: self.__dessinerPlan())

    def __creerOngletClients(self, onglets):
        """Création de clients, liste des clients, abonnements et pack garanti."""
        onglet = ttk.Frame(onglets, padding=8)
        onglets.add(onglet, text="Clients et abonnements")

        gauche = ttk.Frame(onglet)
        gauche.pack(side="left", fill="y", padx=(0, 8))

        form = ttk.LabelFrame(gauche, text="Nouveau client", padding=8)
        form.pack(fill="x")
        self.champsClient = {}
        for ligne, (cle, libelle) in enumerate([
                ("nom", "Nom"), ("adresse", "Adresse"),
                ("immat", "Immatriculation (AB-123-CD)"),
                ("hauteur", "Hauteur de la voiture (m)"),
                ("longueur", "Longueur de la voiture (m)")]):
            ttk.Label(form, text=libelle).grid(row=ligne, column=0, sticky="w", pady=2)
            champ = ttk.Entry(form, width=22)
            champ.grid(row=ligne, column=1, pady=2, padx=4)
            self.champsClient[cle] = champ
        ttk.Button(form, text="Créer le client", command=self.nouveauClient).grid(
            row=5, column=0, columnspan=2, pady=(6, 0), sticky="ew")

        abo = ttk.LabelFrame(gauche, text="Abonnement du client sélectionné", padding=8)
        abo.pack(fill="x", pady=8)
        ttk.Label(abo, text="Formule :").pack(anchor="w")
        self.varFormule = tk.StringVar()
        self.choixFormule = ttk.Combobox(abo, textvariable=self.varFormule, state="readonly", width=32)
        self.choixFormule.pack(fill="x", pady=2)
        ttk.Label(abo, text="Le pack garanti réserve une place au client et, si le\n"
                            "parking est plein, gare sa voiture chez un partenaire.",
                  foreground=GRIS).pack(anchor="w", pady=2)
        ttk.Button(abo, text="S'abonner", command=self.sAbonner).pack(fill="x", pady=2)
        ttk.Button(abo, text="Se désabonner", command=self.seDesabonner).pack(fill="x", pady=2)

        colonne = ttk.Frame(onglet)
        colonne.pack(side="left", fill="both", expand=True)
        droite = ttk.LabelFrame(colonne, text="Clients (cliquez sur une ligne pour sélectionner le client)", padding=6)
        droite.pack(fill="both", expand=True)
        colonnes = ("nom", "immat", "statut", "lieu", "services")
        self.tableClients = ttk.Treeview(droite, columns=colonnes, show="headings", height=8)
        for col, titre, largeur in [("nom", "Nom", 100), ("immat", "Immatriculation", 110),
                                    ("statut", "Statut", 160), ("lieu", "Voiture", 120),
                                    ("services", "Services", 70)]:
            self.tableClients.heading(col, text=titre)
            self.tableClients.column(col, width=largeur)
        self.tableClients.pack(fill="both", expand=True)
        self.tableClients.tag_configure("regulier", foreground=ORANGE)
        self.tableClients.bind("<<TreeviewSelect>>", self.__selectionnerDepuisTable)
        ttk.Label(droite, text="En orange : client régulier non abonné, à qui proposer un abonnement.",
                  foreground=GRIS).pack(anchor="w")

        # trace de passage de la voiture du client sélectionné
        histo = ttk.LabelFrame(colonne, text="Passages de la voiture du client sélectionné", padding=6)
        histo.pack(fill="both", expand=True, pady=(8, 0))
        self.tableHistorique = ttk.Treeview(histo, columns=("lieu", "entree", "sortie", "motif"),
                                            show="headings", height=6)
        for col, titre, largeur in [("lieu", "Lieu", 150), ("entree", "Entrée", 140),
                                    ("sortie", "Sortie", 140), ("motif", "Motif", 160)]:
            self.tableHistorique.heading(col, text=titre)
            self.tableHistorique.column(col, width=largeur)
        self.tableHistorique.pack(fill="both", expand=True)

    def __creerOngletEntreeSortie(self, onglets):
        """Use cases « Se garer » et « Reprendre la voiture »."""
        onglet = ttk.Frame(onglets, padding=8)
        onglets.add(onglet, text="Entrée / sortie")

        entree = ttk.LabelFrame(onglet, text="Se garer", padding=10)
        entree.pack(side="left", fill="both", expand=True, padx=(0, 4))
        ttk.Label(entree, text="Accès utilisé :").pack(anchor="w")
        self.varAccesEntree = tk.IntVar(value=1)
        for numero in (1, 2):
            ttk.Radiobutton(entree, text=f"Accès {numero}", value=numero,
                            variable=self.varAccesEntree).pack(anchor="w")
        ttk.Label(entree, text="La caméra lit l'immatriculation et les dimensions,\n"
                               "puis la borne pose ses questions (carte, paiement,\n"
                               "abonnement) avant de délivrer le ticket.",
                  foreground=GRIS).pack(anchor="w", pady=6)
        ttk.Button(entree, text="Entrer dans le parking", command=self.seGarer).pack(fill="x", pady=4)
        ttk.Label(entree, text="Dernier ticket délivré :").pack(anchor="w", pady=(12, 0))
        self.labelTicket = tk.Label(entree, text="aucun", font=("Courier", 14, "bold"),
                                    relief="groove", padx=8, pady=6)
        self.labelTicket.pack(fill="x")

        sortie = ttk.LabelFrame(onglet, text="Reprendre ma voiture", padding=10)
        sortie.pack(side="left", fill="both", expand=True, padx=(4, 0))
        ttk.Label(sortie, text="Accès utilisé :").pack(anchor="w")
        self.varAccesSortie = tk.IntVar(value=1)
        for numero in (1, 2):
            ttk.Radiobutton(sortie, text=f"Accès {numero}", value=numero,
                            variable=self.varAccesSortie).pack(anchor="w")
        ttk.Label(sortie, text="Ticket (ex. A1-AB123CD-0930) :").pack(anchor="w", pady=(8, 0))
        self.varTicket = tk.StringVar()
        ttk.Entry(sortie, textvariable=self.varTicket, width=28).pack(fill="x")
        ttk.Label(sortie, text="Un super-abonné, ou une voiture garée chez le partenaire,\n"
                               "sort sans ticket.", foreground=GRIS).pack(anchor="w", pady=6)
        ttk.Button(sortie, text="Reprendre la voiture", command=self.sortir).pack(fill="x", pady=4)

    def __creerOngletServices(self, onglets):
        """Maintenance, entretien et livraison (réservés aux abonnés)."""
        onglet = ttk.Frame(onglets, padding=8)
        onglets.add(onglet, text="Services")

        gauche = ttk.LabelFrame(onglet, text="Demander ou modifier un service", padding=10)
        gauche.pack(side="left", fill="y", padx=(0, 8))
        self.varService = tk.StringVar(value="maintenance")
        for valeur, texte in [("maintenance", "Maintenance"), ("entretien", "Entretien"),
                              ("livraison", "Livraison")]:
            ttk.Radiobutton(gauche, text=texte, value=valeur, variable=self.varService).pack(anchor="w")

        livraison = ttk.LabelFrame(gauche, text="Livraison", padding=6)
        livraison.pack(fill="x", pady=8)
        ttk.Label(livraison, text="Date (jj/mm/aaaa)").grid(row=0, column=0, sticky="w")
        self.champDate = ttk.Entry(livraison, width=14)
        self.champDate.insert(0, datetime.now().strftime("%d/%m/%Y"))
        self.champDate.grid(row=0, column=1, pady=2, sticky="w")
        ttk.Label(livraison, text="Heure (0-23)").grid(row=1, column=0, sticky="w")
        self.champHeure = ttk.Spinbox(livraison, from_=0, to=23, width=5)
        self.champHeure.set(18)
        self.champHeure.grid(row=1, column=1, pady=2, sticky="w")
        ttk.Label(livraison, text="Adresse").grid(row=2, column=0, sticky="w")
        self.champAdresse = ttk.Entry(livraison, width=26)
        self.champAdresse.grid(row=2, column=1, pady=2)
        self.champsLivraison = [self.champDate, self.champHeure, self.champAdresse]
        # les champs s'activent dès que le choix du service change
        self.varService.trace_add("write", lambda *args: self.__activerChampsLivraison())

        ttk.Button(gauche, text="Demander le service", command=self.demanderService).pack(fill="x", pady=2)
        ttk.Button(gauche, text="Modifier la livraison en attente",
                   command=self.modifierLivraison).pack(fill="x", pady=2)
        ttk.Label(gauche, text="Changer la date, l'heure ou l'adresse\n"
                               "(comme sur simple coup de fil).",
                  foreground=GRIS).pack(anchor="w")
        self.__activerChampsLivraison()

        droite = ttk.LabelFrame(onglet, text="Services en attente du client sélectionné", padding=6)
        droite.pack(side="left", fill="both", expand=True)
        self.listeServices = tk.Listbox(droite, height=10)
        self.listeServices.pack(fill="both", expand=True)
        ttk.Button(droite, text="Réaliser les services en attente",
                   command=self.realiserServices).pack(fill="x", pady=(6, 0))

    def __creerOngletStatistiques(self, onglets):
        """Consultation et édition des statistiques."""
        onglet = ttk.Frame(onglets, padding=8)
        onglets.add(onglet, text="Statistiques")
        boutons = ttk.Frame(onglet)
        boutons.pack(fill="x")
        ttk.Button(boutons, text="Actualiser", command=self.rafraichir).pack(side="left")
        ttk.Label(boutons, text="   Éditer :").pack(side="left")
        for texte, format, extension in [("Texte (.txt)", "texte", ".txt"),
                                         ("Page web (.html)", "html", ".html"),
                                         ("Plan du parking (.svg)", "image", ".svg")]:
            ttk.Button(boutons, text=texte,
                       command=lambda f=format, x=extension: self.editerStatistiques(f, x)
                       ).pack(side="left", padx=2)

        periode = ttk.Frame(onglet)
        periode.pack(fill="x", pady=(8, 0))
        ttk.Label(periode, text="Passages du").pack(side="left")
        aujourdhui = datetime.now().strftime("%d/%m/%Y")
        self.champDebut = ttk.Entry(periode, width=11)
        self.champDebut.insert(0, aujourdhui)
        self.champDebut.pack(side="left", padx=4)
        ttk.Label(periode, text="au").pack(side="left")
        self.champFin = ttk.Entry(periode, width=11)
        self.champFin.insert(0, aujourdhui)
        self.champFin.pack(side="left", padx=4)
        ttk.Button(periode, text="Compter", command=self.compterPassages).pack(side="left", padx=4)
        self.labelPeriode = ttk.Label(periode, text="")
        self.labelPeriode.pack(side="left", padx=6)

        self.texteStats = tk.Text(onglet, height=20, font=("Courier", 11), state="disabled")
        self.texteStats.pack(fill="both", expand=True, pady=(8, 0))

    def __creerJournal(self):
        """Zone du bas : tous les messages renvoyés par le contrôleur."""
        cadre = ttk.LabelFrame(self.racine, text="Journal", padding=4)
        cadre.pack(fill="x", padx=8, pady=(0, 8))
        self.texteJournal = tk.Text(cadre, height=6, state="disabled", wrap="word")
        defil = ttk.Scrollbar(cadre, command=self.texteJournal.yview)
        self.texteJournal.config(yscrollcommand=defil.set)
        defil.pack(side="right", fill="y")
        self.texteJournal.pack(fill="x")
        self.texteJournal.tag_config("erreur", foreground=ROUGE)
        self.texteJournal.tag_config("ok", foreground=VERT)

    # Affichage

    def journal(self, message, reussi=None):
        """
        Ajoute une ligne au journal.

        :param reussi: True (vert), False (rouge) ou None (noir)
        """
        tag = {True: "ok", False: "erreur"}.get(reussi, "")
        self.texteJournal.config(state="normal")
        self.texteJournal.insert("end", f"[{datetime.now():%H:%M:%S}] {message}\n", tag)
        self.texteJournal.see("end")
        self.texteJournal.config(state="disabled")

    def clientSelectionne(self):
        """:return: le client choisi en haut de la fenêtre (Client), ou None"""
        indice = self.choixClient.current()
        return self.ctrl.getClient(indice + 1) if indice >= 0 else None

    def __exigerClient(self):
        """:return: le client sélectionné, ou None après avoir prévenu l'utilisateur"""
        client = self.clientSelectionne()
        if client is None:
            messagebox.showwarning("DreamPark", "Sélectionnez d'abord un client "
                                                "(ou créez-en un dans l'onglet « Clients »).")
        return client

    def rafraichir(self):
        """Met à jour tout ce qui est affiché à partir du contrôleur."""
        # liste des clients (le bandeau et le tableau)
        indice = self.choixClient.current()
        noms = [f"{c.nom} ({c.maVoiture.immatriculation})" for c in self.ctrl.clients]
        self.choixClient["values"] = noms
        if noms:
            self.choixClient.current(indice if 0 <= indice < len(noms) else 0)
        else:
            self.varClient.set("")

        self.tableClients.delete(*self.tableClients.get_children())
        for i, c in enumerate(self.ctrl.clients):
            statut, tags = self.ctrl.statut(c), ()
            if self.ctrl.estRegulier(c):
                statut, tags = statut + " (régulier)", ("regulier",)
            self.tableClients.insert("", "end", iid=str(i), tags=tags, values=(
                c.nom, c.maVoiture.immatriculation, statut, self.ctrl.lieu(c),
                len(self.ctrl.servicesEnAttente(c))))
        if 0 <= self.choixClient.current() < len(self.ctrl.clients):
            self.tableClients.selection_set(str(self.choixClient.current()))

        client = self.clientSelectionne()
        if client is None:
            self.infoClient.config(text="aucun client")
        else:
            self.infoClient.config(text=f"{self.ctrl.statut(client)}, voiture : {self.ctrl.lieu(client)}")
            ticket = self.tickets.get(client.maVoiture.immatriculation, "")
            self.varTicket.set(ticket if self.ctrl.estDejaGare(client) else "")

        # formules d'abonnement
        self.choixFormule["values"] = [
            f"{ab.libelle} ({ab.prix} €)" + (" : pack garanti" if ab.estPackGar else "")
            for ab in self.ctrl.abonnements]
        if self.ctrl.abonnements and self.choixFormule.current() < 0:
            self.choixFormule.current(0)

        # panneaux et plan
        for label, texte in zip(self.panneaux, self.ctrl.panneaux()):
            label.config(text=texte)
        self.__dessinerPlan()
        partenaire = self.ctrl.voituresPartenaire()
        self.labelPartenaire.config(
            text=f"{len(partenaire)} voiture(s) garée(s)" + (f" : {', '.join(partenaire)}" if partenaire
                                                             else ""))

        # passages du client
        self.tableHistorique.delete(*self.tableHistorique.get_children())
        if client is not None:
            for ligne in self.ctrl.historiqueClient(client):
                sortie = f"{ligne['fin']:%d/%m/%Y %H:%M}" if ligne["fin"] else "encore garée"
                motif = "retour d'un service" if ligne["parService"] else "stationnement"
                self.tableHistorique.insert("", "end", values=(
                    ligne["lieu"], f"{ligne['debut']:%d/%m/%Y %H:%M}", sortie, motif))

        # services en attente
        self.listeServices.delete(0, "end")
        if client is not None:
            for service in self.ctrl.servicesEnAttente(client):
                self.listeServices.insert("end", self.__decrireService(service))

        # statistiques
        self.texteStats.config(state="normal")
        self.texteStats.delete("1.0", "end")
        self.texteStats.insert("1.0", EditionTexte().contenu(self.ctrl.statistiques()))
        self.texteStats.config(state="disabled")

    def __decrireService(self, service):
        """:return: une ligne lisible pour un service en attente (str)"""
        nom = type(service).__name__
        texte = f"{nom} (demande du {service.dateDemande:%d/%m/%Y à %H:%M})"
        if hasattr(service, "adresse"):
            jour = service.dateLivraison
            if hasattr(jour, "strftime"):
                jour = jour.strftime("%d/%m/%Y")
            texte += f" : le {jour} à {service.heure}h, {service.adresse}"
        return texte

    def __dessinerPlan(self):
        """Dessine une rangée de places par niveau, en vert (libre) ou rouge (occupée)."""
        c = self.plan
        c.delete("all")
        niveaux = {}
        for place in self.ctrl.plan():
            niveaux.setdefault(place["niveau"], []).append(place)
        if not niveaux:
            return
        largeurDispo = max(c.winfo_width(), 400)
        nbColonnes = max(len(p) for p in niveaux.values())
        marge, hauteur = 12, 90
        largeur = min(150, (largeurDispo - 90 - marge * nbColonnes) // nbColonnes)
        for ligne, (niveau, places) in enumerate(niveaux.items()):
            y = marge + ligne * (hauteur + 30)
            c.create_text(8, y + hauteur // 2, text=f"Niveau {niveau}", anchor="w",
                          font=("TkDefaultFont", 10, "bold"), angle=0)
            for colonne, place in enumerate(places):
                x = 90 + colonne * (largeur + marge)
                couleur = VERT if place["estLibre"] else ROUGE
                c.create_rectangle(x, y, x + largeur, y + hauteur, fill=couleur, outline="")
                c.create_text(x + largeur // 2, y + 18, text=place["idPlace"], fill="white",
                              font=("TkDefaultFont", 12, "bold"))
                c.create_text(x + largeur // 2, y + 42, fill="white",
                              text=f"{place['longueur']:.2f} x {place['hauteur']:.2f} m")
                c.create_text(x + largeur // 2, y + 66, fill="white",
                              text=place["immat"] or "libre")

    def __selectionnerDepuisTable(self, event=None):
        """Un clic dans le tableau des clients change le client sélectionné."""
        selection = self.tableClients.selection()
        if selection and int(selection[0]) != self.choixClient.current():
            self.choixClient.current(int(selection[0]))
            self.rafraichir()

    def __activerChampsLivraison(self):
        """Les champs de livraison ne servent que pour une livraison."""
        etat = "normal" if self.varService.get() == "livraison" else "disabled"
        for champ in self.champsLivraison:
            champ.config(state=etat)

    # Actions

    def nouveauClient(self):
        """Crée un client et sa voiture à partir du formulaire."""
        valeurs = {cle: champ.get().strip() for cle, champ in self.champsClient.items()}
        if not all(valeurs.values()):
            messagebox.showwarning("Nouveau client", "Tous les champs sont obligatoires.")
            return
        try:
            hauteur = float(valeurs["hauteur"].replace(",", "."))
            longueur = float(valeurs["longueur"].replace(",", "."))
        except ValueError:
            messagebox.showwarning("Nouveau client", "La hauteur et la longueur sont des nombres "
                                                     "(par exemple 1.80).")
            return
        try:
            client = self.ctrl.nouveauClient(valeurs["nom"], valeurs["adresse"],
                                             valeurs["immat"].upper(), hauteur, longueur)
        except ValueError as e:
            self.journal(f"Erreur : {e}", False)
            return
        for champ in self.champsClient.values():
            champ.delete(0, "end")
        self.rafraichir()
        self.choixClient.current(len(self.ctrl.clients) - 1)
        self.rafraichir()
        self.journal(f"Client {client.nom} créé.", True)

    def sAbonner(self):
        """Abonne le client sélectionné à la formule choisie."""
        client = self.__exigerClient()
        if client is None:
            return
        abonnement = self.ctrl.getAbonnement(self.choixFormule.current() + 1)
        if abonnement is None:
            return
        self.ctrl.sAbonner(client, abonnement)
        self.journal(f"{client.nom} est maintenant {self.ctrl.statut(client)} ({abonnement.libelle}).", True)
        self.rafraichir()

    def seDesabonner(self):
        """Met fin à l'abonnement du client sélectionné."""
        client = self.__exigerClient()
        if client is None:
            return
        reussi, message = self.ctrl.seDesabonner(client)
        self.journal(message, reussi)
        self.rafraichir()

    def seGarer(self):
        """Use case « Se garer » : caméra, borne (questions), ticket, téléporteur."""
        client = self.__exigerClient()
        if client is None:
            return
        if self.ctrl.estDejaGare(client):
            self.journal(f"La voiture de {client.nom} est déjà garée ({self.ctrl.lieu(client)}).", False)
            return
        numAcces = self.varAccesEntree.get()
        self.journal(f"Accès {numAcces}, carte lue : {self.ctrl.statut(client)}")

        # pas de place : on refuse avant de faire payer (sauf super-abonné)
        raison = self.ctrl.raisonRefus(client)
        if raison is not None and not client.estSuperAbonne:
            self.journal(f"Accès refusé : {raison}", False)
            messagebox.showinfo("Accès refusé", raison)
            return

        modePaiement, choixAbonnement = "CB", None
        textes = self.ctrl.textesBorne(client, numAcces)
        if not client.estAbonne:
            reponse = BorneDialogue(self.racine, textes, self.ctrl.abonnements).resultat
            if reponse is None:
                self.journal("Entrée annulée à la borne.")
                return
            modePaiement, choixAbonnement = reponse
        else:
            for texte in textes:
                self.journal(f"Borne : {texte}")

        reussi, message = self.ctrl.seGarer(client, numAcces, modePaiement, choixAbonnement)
        self.journal(message, reussi)
        if reussi:
            if message.startswith("Ticket : "):
                ticket = message[len("Ticket : "):]
                self.tickets[client.maVoiture.immatriculation] = ticket
                self.labelTicket.config(text=ticket)
            self.journal(f"Voiture de {client.nom} téléportée : {self.ctrl.lieu(client)}.", True)
        self.rafraichir()

    def sortir(self):
        """Use case « Reprendre la voiture »."""
        client = self.__exigerClient()
        if client is None:
            return
        if not self.ctrl.estDejaGare(client):
            self.journal(f"La voiture de {client.nom} n'est pas garée.", False)
            return
        ticket = self.varTicket.get().strip() or None
        reussi, message = self.ctrl.sortir(client, self.varAccesSortie.get(), ticket)
        self.journal(message, reussi)
        if reussi:
            self.tickets.pop(client.maVoiture.immatriculation, None)
        self.rafraichir()

    def __lireLivraison(self):
        """:return: (date, heure, adresse) saisies, ou None si la saisie est invalide"""
        try:
            dateLiv = datetime.strptime(self.champDate.get().strip(), "%d/%m/%Y").date()
        except ValueError:
            messagebox.showwarning("Livraison", "Date invalide, exemple : 25/12/2026.")
            return None
        try:
            heure = int(self.champHeure.get())
        except ValueError:
            messagebox.showwarning("Livraison", "L'heure est un nombre entre 0 et 23.")
            return None
        return dateLiv, heure, self.champAdresse.get().strip()

    def demanderService(self):
        """Demande une maintenance, un entretien ou une livraison."""
        client = self.__exigerClient()
        if client is None:
            return
        typeService = self.varService.get()
        if typeService == "livraison":
            saisie = self.__lireLivraison()
            if saisie is None:
                return
            reussi, message = self.ctrl.demanderService(client, "livraison", *saisie)
        else:
            reussi, message = self.ctrl.demanderService(client, typeService)
        self.journal(message, reussi)
        self.rafraichir()

    def modifierLivraison(self):
        """Modifie la livraison en attente avec la date, l'heure et l'adresse saisies."""
        client = self.__exigerClient()
        if client is None:
            return
        self.varService.set("livraison")
        saisie = self.__lireLivraison()
        if saisie is None:
            return
        reussi, message = self.ctrl.modifierLivraison(client, *saisie)
        self.journal(message, reussi)
        self.rafraichir()

    def realiserServices(self):
        """Réalise les services en attente du client sélectionné."""
        client = self.__exigerClient()
        if client is None:
            return
        messages = self.ctrl.realiserServices(client)
        if not messages:
            self.journal(f"{client.nom} n'a aucun service en attente.")
        for message in messages:
            self.journal(message, "impossible" not in message)
        self.rafraichir()

    def compterPassages(self):
        """Affiche le nombre de passages entre les deux dates saisies."""
        try:
            debut = datetime.strptime(self.champDebut.get().strip(), "%d/%m/%Y").date()
            fin = datetime.strptime(self.champFin.get().strip(), "%d/%m/%Y").date()
        except ValueError:
            self.labelPeriode.config(text="Date invalide, exemple : 25/12/2026", foreground=ROUGE)
            return
        try:
            nb = self.ctrl.nbPassagesPeriode(debut, fin)
        except ValueError as e:
            self.labelPeriode.config(text=str(e), foreground=ROUGE)
            return
        self.labelPeriode.config(text=f"{nb} passage(s)", foreground="")

    def editerStatistiques(self, format, extension):
        """Enregistre les statistiques dans un fichier choisi par l'utilisateur."""
        chemin = filedialog.asksaveasfilename(
            parent=self.racine, title="Éditer les statistiques", defaultextension=extension,
            initialfile=f"statistiques{extension}", filetypes=[(format, f"*{extension}")])
        if not chemin:
            return
        try:
            self.journal(f"Fichier créé : {self.ctrl.editerStatistiques(format, chemin)}", True)
        except OSError as e:
            self.journal(f"Impossible d'écrire le fichier : {e}", False)

    def sauvegarder(self):
        """Sauvegarde dans le dernier fichier utilisé, ou dans un fichier daté."""
        chemin = self.cheminSauvegarde or self.ctrl.nomSauvegardeDatee()
        dossier = os.path.dirname(chemin)
        if dossier:
            os.makedirs(dossier, exist_ok=True)
        self.__sauvegarderDans(chemin)

    def sauvegarderSous(self):
        """Sauvegarde dans un fichier choisi par l'utilisateur."""
        os.makedirs(self.ctrl.DOSSIER_SAUVEGARDES, exist_ok=True)
        chemin = filedialog.asksaveasfilename(
            parent=self.racine, title="Sauvegarder le parking", defaultextension=".json",
            initialdir=self.ctrl.DOSSIER_SAUVEGARDES,
            initialfile=os.path.basename(self.ctrl.nomSauvegardeDatee()),
            filetypes=[("Sauvegarde DreamPark", "*.json")])
        if chemin:
            self.__sauvegarderDans(chemin)

    def __sauvegarderDans(self, chemin):
        """Appelle le contrôleur et retient le fichier si tout s'est bien passé."""
        reussi, message = self.ctrl.sauvegarder(chemin)
        if reussi:
            self.cheminSauvegarde = chemin
        self.journal(message, reussi)

    def charger(self):
        """Remplace le parking en cours par celui d'une sauvegarde."""
        chemin = filedialog.askopenfilename(
            parent=self.racine, title="Charger une sauvegarde",
            initialdir=self.ctrl.DOSSIER_SAUVEGARDES if os.path.isdir(self.ctrl.DOSSIER_SAUVEGARDES) else ".",
            filetypes=[("Sauvegarde DreamPark", "*.json"), ("Tous les fichiers", "*")])
        if not chemin:
            return
        if not messagebox.askyesno("Charger une sauvegarde",
                                   "Le parking en cours sera remplacé. Continuer ?"):
            return
        reussi, message = self.ctrl.charger(chemin)
        self.journal(message, reussi)
        if reussi:
            self.cheminSauvegarde = chemin
            self.tickets.clear()
            self.labelTicket.config(text="aucun")
            self.choixClient.set("")
        self.rafraichir()


class BorneDialogue:
    """
    Fenêtre de la borne pour un client non abonné : mode de paiement et
    abonnement proposé, avant la délivrance du ticket.
    """

    def __init__(self, parent, textes, abonnements):
        """
        :param textes: ce que la borne affiche (list de str, fournie par le contrôleur)
        :param abonnements: les formules proposées (list d'Abonnement)
        """
        self.resultat = None
        self.abonnements = abonnements
        self.fenetre = tk.Toplevel(parent)
        self.fenetre.title("Borne à tickets")
        self.fenetre.transient(parent)
        self.fenetre.resizable(False, False)
        cadre = ttk.Frame(self.fenetre, padding=12)
        cadre.pack(fill="both", expand=True)
        for texte in textes:
            ttk.Label(cadre, text=texte, wraplength=380).pack(anchor="w", pady=2)

        ttk.Label(cadre, text="Mode de paiement :", font=("TkDefaultFont", 10, "bold")).pack(
            anchor="w", pady=(10, 0))
        self.varPaiement = tk.StringVar(value="CB")
        ttk.Radiobutton(cadre, text="Carte bancaire", value="CB", variable=self.varPaiement).pack(anchor="w")
        ttk.Radiobutton(cadre, text="Espèces", value="espèces", variable=self.varPaiement).pack(anchor="w")

        ttk.Label(cadre, text="Prendre un abonnement ?", font=("TkDefaultFont", 10, "bold")).pack(
            anchor="w", pady=(10, 0))
        self.choix = ttk.Combobox(cadre, state="readonly", width=34, values=
                                  ["Non merci"] + [f"{ab.libelle} ({ab.prix} €)" for ab in abonnements])
        self.choix.current(0)
        self.choix.pack(anchor="w")

        boutons = ttk.Frame(cadre)
        boutons.pack(fill="x", pady=(12, 0))
        ttk.Button(boutons, text="Annuler", command=self.fenetre.destroy).pack(side="right")
        ttk.Button(boutons, text="Valider et prendre le ticket", command=self.valider).pack(
            side="right", padx=6)

        self.fenetre.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.fenetre.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.fenetre.winfo_height()) // 3
        self.fenetre.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.fenetre.grab_set()
        parent.wait_window(self.fenetre)

    def valider(self):
        """Retient les réponses du client et ferme la borne."""
        indice = self.choix.current()
        abonnement = self.abonnements[indice - 1] if indice > 0 else None
        self.resultat = (self.varPaiement.get(), abonnement)
        self.fenetre.destroy()
