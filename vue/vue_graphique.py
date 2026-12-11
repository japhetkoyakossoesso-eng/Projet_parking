"""
Vue graphique de l'application (Tkinter).

Comme la vue console, elle ne contient aucune règle métier : elle lit ce que
l'utilisateur saisit, appelle le contrôleur, puis affiche le résultat.

Organisation de la fenêtre :
- à gauche, un menu sombre pour passer d'une page à l'autre ;
- en haut, le titre de la page et le client sélectionné (utilisé par toutes les actions) ;
- au centre, la page choisie, découpée en cartes blanches ;
- en bas, le journal des messages renvoyés par le contrôleur.

On utilise seulement Tkinter et le thème ttk « clam », que l'on recolore :
pas de bibliothèque à installer.
"""

import os
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog, font

from vue.edition import EditionTexte, editer

# Couleurs de l'interface
FOND = "#f1f3f9"         # fond des pages
CARTE = "#ffffff"        # fond des cartes
BORD = "#e3e6ef"         # bordure des cartes
MENU = "#141a33"         # menu de gauche
MENU_SURVOL = "#232b52"
ACCENT = "#5b5bd6"       # couleur principale (boutons, page active)
ACCENT_FONCE = "#4646b8"
TEXTE = "#1d2135"
GRIS = "#6b7285"
ROUGE = "#dc2626"
ORANGE = "#ea580c"
JAUNE = "#f5b300"

# Couleurs du plan du parking
LIBRE = "#10b981"
LIBRE_FOND = "#e8faf2"
OCCUPEE = "#ef4444"
OCCUPEE_FOND = "#fdeeee"
ROUTE = "#3a3f55"

PAGES = ["Parking", "Clients", "Entrée / sortie", "Services", "Statistiques"]
ICONES = {"Parking": "▦", "Clients": "◉", "Entrée / sortie": "⇄",
          "Services": "✦", "Statistiques": "▮"}
SOUS_TITRES = {
    "Parking": "Vue d'ensemble des places, en temps réel.",
    "Clients": "Clients, voitures et abonnements.",
    "Entrée / sortie": "Se garer et reprendre sa voiture.",
    "Services": "Maintenance, entretien et livraison.",
    "Statistiques": "Fréquentation du parking et éditions.",
}


def choisirPolice(racine):
    """:return: une police moderne disponible sur la machine (str)"""
    disponibles = set(font.families(racine))
    for nom in ("SF Pro Text", "Helvetica Neue", "Segoe UI", "Inter", "Ubuntu", "DejaVu Sans"):
        if nom in disponibles:
            return nom
    return "TkDefaultFont"


def rectangleArrondi(canvas, x1, y1, x2, y2, rayon=12, **options):
    """Dessine un rectangle aux coins arrondis (un polygone lissé) sur le canvas."""
    r = rayon
    points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
              x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(points, smooth=True, **options)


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
        self.racine.geometry("1240x800")
        self.racine.minsize(1080, 700)
        self.racine.configure(bg=FOND)
        self.cheminSauvegarde = None
        # derniers tickets délivrés, par immatriculation, pour préremplir la sortie
        self.tickets = {}

        self.police = choisirPolice(self.racine)
        self.__creerStyle()
        self.__creerMenu()
        self.__creerMenuLateral()

        principal = tk.Frame(self.racine, bg=FOND)
        principal.pack(side="left", fill="both", expand=True)
        self.__creerEnTete(principal)
        self.__creerJournal(principal)

        # toutes les pages sont empilées au même endroit, on remonte celle qu'on veut voir
        contenu = tk.Frame(principal, bg=FOND)
        contenu.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        contenu.rowconfigure(0, weight=1)
        contenu.columnconfigure(0, weight=1)
        self.pages = {}
        for nom, creer in [("Parking", self.__creerPageParking),
                           ("Clients", self.__creerPageClients),
                           ("Entrée / sortie", self.__creerPageEntreeSortie),
                           ("Services", self.__creerPageServices),
                           ("Statistiques", self.__creerPageStatistiques)]:
            page = tk.Frame(contenu, bg=FOND)
            page.grid(row=0, column=0, sticky="nsew")
            creer(page)
            self.pages[nom] = page

        self.afficherPage("Parking")
        self.rafraichir()
        self.journal("Bienvenue dans DreamPark. Commencez par créer un client (page « Clients »).")

    def lancer(self):
        """Affiche la fenêtre et attend les actions de l'utilisateur."""
        self.racine.mainloop()

    # Style

    def __creerStyle(self):
        """Recolore le thème clam de ttk avec les couleurs de DreamPark."""
        p = self.police
        style = ttk.Style(self.racine)
        style.theme_use("clam")
        style.configure(".", background=CARTE, foreground=TEXTE, font=(p, 11),
                        bordercolor=BORD, lightcolor=CARTE, darkcolor=CARTE)
        style.configure("TFrame", background=CARTE)
        style.configure("TLabel", background=CARTE, foreground=TEXTE)
        style.configure("Gris.TLabel", foreground=GRIS, font=(p, 10))
        style.configure("TRadiobutton", background=CARTE, indicatorcolor=CARTE)
        style.map("TRadiobutton", indicatorcolor=[("selected", ACCENT)],
                  background=[("active", CARTE)])

        style.configure("TEntry", fieldbackground="#f7f8fc", padding=6, bordercolor=BORD)
        style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
        style.configure("TSpinbox", fieldbackground="#f7f8fc", padding=5, arrowsize=12)
        style.configure("TCombobox", fieldbackground="#f7f8fc", padding=5, arrowsize=14)
        style.map("TCombobox", fieldbackground=[("readonly", "#f7f8fc")],
                  selectbackground=[("readonly", "#f7f8fc")],
                  selectforeground=[("readonly", TEXTE)])

        # boutons : un bouton principal (violet) et un bouton secondaire (clair)
        style.configure("Accent.TButton", background=ACCENT, foreground="white",
                        font=(p, 11, "bold"), padding=(14, 9), borderwidth=0)
        style.map("Accent.TButton", background=[("pressed", ACCENT_FONCE), ("active", ACCENT_FONCE)])
        style.configure("TButton", background="#eceefa", foreground=ACCENT,
                        font=(p, 11), padding=(12, 8), borderwidth=0)
        style.map("TButton", background=[("pressed", "#dcdff5"), ("active", "#dcdff5")])

        # tableaux
        style.configure("Treeview", background=CARTE, fieldbackground=CARTE, rowheight=30,
                        font=(p, 11), borderwidth=0)
        style.configure("Treeview.Heading", background="#f4f5fb", foreground=GRIS,
                        font=(p, 10, "bold"), padding=6, borderwidth=0)
        style.map("Treeview", background=[("selected", "#e6e6fb")],
                  foreground=[("selected", TEXTE)])
        style.configure("Vertical.TScrollbar", background="#e9ebf3", troughcolor=CARTE,
                        borderwidth=0, arrowsize=12)

    def __carte(self, parent, titre=None, sousTitre=None):
        """
        Crée une carte blanche avec un titre.

        :return: le cadre intérieur, où placer le contenu de la carte (ttk.Frame) ;
            son attribut bord est le cadre extérieur, à placer avec pack ou grid
        """
        bord = tk.Frame(parent, bg=CARTE, highlightthickness=1, highlightbackground=BORD)
        interieur = ttk.Frame(bord, padding=(16, 12))
        interieur.pack(fill="both", expand=True)
        if titre:
            ttk.Label(interieur, text=titre, font=(self.police, 13, "bold")).pack(anchor="w")
        if sousTitre:
            ttk.Label(interieur, text=sousTitre, style="Gris.TLabel").pack(anchor="w", pady=(0, 8))
        elif titre:
            tk.Frame(interieur, height=8, bg=CARTE).pack()
        interieur.bord = bord
        return interieur

    def __indicateur(self, parent, titre, couleur):
        """
        Crée une petite carte avec un chiffre clé.

        :return: le label qui affiche la valeur (tk.Label)
        """
        carte = tk.Frame(parent, bg=CARTE, highlightthickness=1, highlightbackground=BORD)
        tk.Frame(carte, bg=couleur, width=5).pack(side="left", fill="y")
        texte = tk.Frame(carte, bg=CARTE, padx=14, pady=8)
        texte.pack(side="left", fill="both", expand=True)
        tk.Label(texte, text=titre.upper(), bg=CARTE, fg=GRIS,
                 font=(self.police, 9, "bold")).pack(anchor="w")
        valeur = tk.Label(texte, text="-", bg=CARTE, fg=TEXTE, font=(self.police, 20, "bold"))
        valeur.pack(anchor="w")
        carte.pack(side="left", fill="both", expand=True, padx=(0, 12))
        return valeur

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

    def __creerMenuLateral(self):
        """Le menu sombre de gauche : logo, une entrée par page, sauvegarde."""
        menu = tk.Frame(self.racine, bg=MENU, width=220)
        menu.pack(side="left", fill="y")
        menu.pack_propagate(False)

        logo = tk.Frame(menu, bg=MENU)
        logo.pack(fill="x", padx=20, pady=(24, 30))
        tk.Label(logo, text="P", bg=ACCENT, fg="white", width=2,
                 font=(self.police, 18, "bold")).pack(side="left")
        tk.Label(logo, text=" DreamPark", bg=MENU, fg="white",
                 font=(self.police, 18, "bold")).pack(side="left")

        tk.Label(menu, text="NAVIGATION", bg=MENU, fg="#7d84a8",
                 font=(self.police, 9, "bold")).pack(anchor="w", padx=22, pady=(0, 6))
        # des Label plutôt que des Button : sur Mac, un Button ne change pas de couleur
        self.boutonsMenu = {}
        for nom in PAGES:
            bouton = tk.Label(menu, text=f"  {ICONES[nom]}   {nom}", anchor="w", bg=MENU,
                              fg="#c9cde3", font=(self.police, 12), padx=14, pady=10, cursor="hand2")
            bouton.pack(fill="x", padx=10, pady=2)
            bouton.bind("<Button-1>", lambda e, n=nom: self.afficherPage(n))
            bouton.bind("<Enter>", lambda e, n=nom: self.__survolMenu(n, True))
            bouton.bind("<Leave>", lambda e, n=nom: self.__survolMenu(n, False))
            self.boutonsMenu[nom] = bouton

        # en bas du menu : sauvegarde et chargement
        tk.Label(menu, text="404 Places Not Found", bg=MENU, fg="#5c6390",
                 font=(self.police, 9)).pack(side="bottom", pady=(0, 14))
        bas = tk.Frame(menu, bg=MENU)
        bas.pack(side="bottom", fill="x", padx=10, pady=(0, 8))
        for texte, action in [("  ⤓   Sauvegarder", self.sauvegarder),
                              ("  ⤒   Charger", self.charger)]:
            b = tk.Label(bas, text=texte, anchor="w", bg=MENU, fg="#c9cde3",
                         font=(self.police, 11), padx=14, pady=8, cursor="hand2")
            b.pack(fill="x", pady=1)
            b.bind("<Button-1>", lambda e, a=action: a())
            b.bind("<Enter>", lambda e, w=b: w.config(bg=MENU_SURVOL))
            b.bind("<Leave>", lambda e, w=b: w.config(bg=MENU))

    def __survolMenu(self, nom, dessus):
        """Éclaircit une entrée du menu au passage de la souris (sauf la page active)."""
        if nom != self.pageActive:
            self.boutonsMenu[nom].config(bg=MENU_SURVOL if dessus else MENU)

    def __creerEnTete(self, parent):
        """Titre de la page et choix du client sur lequel portent les actions."""
        entete = tk.Frame(parent, bg=FOND)
        entete.pack(fill="x", padx=20, pady=(18, 12))

        titres = tk.Frame(entete, bg=FOND)
        titres.pack(side="left")
        self.titrePage = tk.Label(titres, text="", bg=FOND, fg=TEXTE, font=(self.police, 22, "bold"))
        self.titrePage.pack(anchor="w")
        self.sousTitrePage = tk.Label(titres, text="", bg=FOND, fg=GRIS, font=(self.police, 11))
        self.sousTitrePage.pack(anchor="w")

        client = tk.Frame(entete, bg=CARTE, highlightthickness=1, highlightbackground=BORD,
                          padx=12, pady=8)
        client.pack(side="right")
        tk.Label(client, text="CLIENT SÉLECTIONNÉ", bg=CARTE, fg=GRIS,
                 font=(self.police, 9, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        self.varClient = tk.StringVar()
        self.choixClient = ttk.Combobox(client, textvariable=self.varClient, state="readonly", width=28)
        self.choixClient.grid(row=1, column=0, pady=(4, 0))
        self.choixClient.bind("<<ComboboxSelected>>", lambda e: self.rafraichir())
        # petite pastille de couleur avec le statut du client
        self.badgeStatut = tk.Label(client, text="", bg="#eef0f6", fg=GRIS, padx=10, pady=3,
                                    font=(self.police, 10, "bold"))
        self.badgeStatut.grid(row=1, column=1, padx=(10, 0), pady=(4, 0))
        self.infoClient = tk.Label(client, text="", bg=CARTE, fg=GRIS, font=(self.police, 10))
        self.infoClient.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def __creerPageParking(self, page):
        """Chiffres clés, panneaux des accès, plan des places et parking partenaire."""
        ligne = tk.Frame(page, bg=FOND)
        ligne.pack(fill="x", pady=(0, 12))
        self.kpiLibres = self.__indicateur(ligne, "Places libres", LIBRE)
        self.kpiOccupation = self.__indicateur(ligne, "Taux d'occupation", ACCENT)
        self.kpiPassages = self.__indicateur(ligne, "Passages", JAUNE)
        self.kpiPartenaire = self.__indicateur(ligne, "Chez le partenaire", ORANGE)

        # les deux panneaux lumineux, comme à l'entrée du parking
        panneaux = tk.Frame(page, bg=FOND)
        panneaux.pack(fill="x", pady=(0, 12))
        self.panneaux = []
        for numero in (1, 2):
            cadre = tk.Frame(panneaux, bg="#0b0f1f", padx=14, pady=6)
            cadre.pack(side="left", fill="x", expand=True, padx=(0, 12) if numero == 1 else 0)
            tk.Label(cadre, text=f"PANNEAU · ACCÈS {numero}", bg="#0b0f1f", fg="#7d84a8",
                     font=(self.police, 9, "bold")).pack(anchor="w")
            texte = tk.Label(cadre, text="", bg="#0b0f1f", fg="#39ff88",
                             font=("Courier", 16, "bold"))
            texte.pack(anchor="w")
            self.panneaux.append(texte)

        plan = self.__carte(page, "Plan du parking",
                            "Vert : place libre. Rouge : place occupée, avec la voiture garée.")
        plan.bord.pack(fill="both", expand=True)
        # la ligne du partenaire est placée avant le canvas pour ne jamais être cachée
        bas = tk.Frame(plan, bg=CARTE)
        bas.pack(side="bottom", fill="x", pady=(8, 0))
        tk.Label(bas, text="Parking partenaire (pack garantie, sans limite de places) : ",
                 bg=CARTE, fg=GRIS, font=(self.police, 10, "bold")).pack(side="left")
        self.labelPartenaire = tk.Label(bas, text="", bg=CARTE, fg=TEXTE, font=(self.police, 10))
        self.labelPartenaire.pack(side="left")

        self.plan = tk.Canvas(plan, bg=CARTE, highlightthickness=0, height=200)
        self.plan.pack(fill="both", expand=True)
        self.plan.bind("<Configure>", lambda e: self.__dessinerPlan())

    def __creerPageClients(self, page):
        """Création de clients, liste des clients, abonnements et passages."""
        gauche = tk.Frame(page, bg=FOND)
        gauche.pack(side="left", fill="y", padx=(0, 12))

        form = self.__carte(gauche, "Nouveau client", "Le client et sa voiture.")
        form.bord.pack(fill="x")
        # deux champs par ligne : (clé, libellé, ligne, colonne)
        grille = ttk.Frame(form)
        grille.pack(fill="x")
        grille.columnconfigure((0, 1), weight=1, uniform="champ")
        self.champsClient = {}
        for cle, libelle, ligne, colonne in [("nom", "Nom", 0, 0), ("adresse", "Adresse", 0, 1),
                                             ("immat", "Immatriculation (AB-123-CD)", 2, 0),
                                             ("hauteur", "Hauteur (m)", 4, 0),
                                             ("longueur", "Longueur (m)", 4, 1)]:
            ttk.Label(grille, text=libelle, style="Gris.TLabel").grid(
                row=ligne, column=colonne, columnspan=2 if cle == "immat" else 1, sticky="w")
            champ = ttk.Entry(grille, width=12)
            champ.grid(row=ligne + 1, column=colonne, columnspan=2 if cle == "immat" else 1,
                       sticky="ew", pady=(2, 6), padx=(0, 6) if colonne == 0 else 0)
            self.champsClient[cle] = champ
        ttk.Button(form, text="Créer le client", style="Accent.TButton",
                   command=self.nouveauClient).pack(fill="x", pady=(4, 0))

        abo = self.__carte(gauche, "Abonnement", "Pack garanti : si DreamPark est plein, la\n"
                                                 "voiture est garée chez un partenaire.")
        abo.bord.pack(fill="x", pady=12)
        self.varFormule = tk.StringVar()
        self.choixFormule = ttk.Combobox(abo, textvariable=self.varFormule, state="readonly")
        self.choixFormule.pack(fill="x", pady=(0, 8))
        boutons = ttk.Frame(abo)
        boutons.pack(fill="x")
        ttk.Button(boutons, text="S'abonner", style="Accent.TButton",
                   command=self.sAbonner).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(boutons, text="Se désabonner",
                   command=self.seDesabonner).pack(side="left", fill="x", expand=True, padx=(4, 0))

        droite = tk.Frame(page, bg=FOND)
        droite.pack(side="left", fill="both", expand=True)
        liste = self.__carte(droite, "Clients", "Cliquez sur une ligne pour choisir le client. En orange :\n"
                                                "client régulier, à qui proposer un abonnement.")
        liste.bord.pack(fill="both", expand=True)
        self.tableClients = ttk.Treeview(liste, columns=("nom", "immat", "statut", "lieu", "services"),
                                         show="headings", height=7)
        for col, titre, largeur in [("nom", "Nom", 110), ("immat", "Plaque", 100),
                                    ("statut", "Statut", 160), ("lieu", "Voiture", 135),
                                    ("services", "Services", 70)]:
            self.tableClients.heading(col, text=titre, anchor="w")
            self.tableClients.column(col, width=largeur, anchor="w")
        self.tableClients.pack(fill="both", expand=True)
        self.tableClients.tag_configure("regulier", foreground=ORANGE)
        self.tableClients.tag_configure("pair", background="#fafbfe")
        self.tableClients.bind("<<TreeviewSelect>>", self.__selectionnerDepuisTable)

        # trace de passage de la voiture du client sélectionné
        histo = self.__carte(droite, "Passages de la voiture", "Toutes les venues du client sélectionné.")
        histo.bord.pack(fill="both", expand=True, pady=(12, 0))
        self.tableHistorique = ttk.Treeview(histo, columns=("lieu", "entree", "sortie", "motif"),
                                            show="headings", height=5)
        for col, titre, largeur in [("lieu", "Lieu", 120), ("entree", "Entrée", 130),
                                    ("sortie", "Sortie", 130), ("motif", "Motif", 150)]:
            self.tableHistorique.heading(col, text=titre, anchor="w")
            self.tableHistorique.column(col, width=largeur, anchor="w")
        self.tableHistorique.pack(fill="both", expand=True)

    def __choixAcces(self, parent, variable):
        """Deux gros boutons « Accès 1 » et « Accès 2 » : celui qui est choisi est violet."""
        cadre = ttk.Frame(parent)
        cadre.pack(fill="x", pady=(0, 12))
        boutons = []

        def colorer(*args):
            for numero, b in enumerate(boutons, start=1):
                actif = variable.get() == numero
                b.config(bg=ACCENT if actif else "#f1f2f8", fg="white" if actif else TEXTE)

        for numero in (1, 2):
            b = tk.Label(cadre, text=f"Accès {numero}", font=(self.police, 12, "bold"),
                         pady=10, cursor="hand2")
            b.pack(side="left", fill="x", expand=True, padx=(0, 6) if numero == 1 else 0)
            b.bind("<Button-1>", lambda e, n=numero: variable.set(n))
            boutons.append(b)
        variable.trace_add("write", colorer)
        colorer()

    def __creerPageEntreeSortie(self, page):
        """Use cases « Se garer » et « Reprendre la voiture »."""
        entree = self.__carte(page, "Se garer", "La caméra lit l'immatriculation et les dimensions, puis la\n"
                                                "borne pose ses questions avant de délivrer le ticket.")
        entree.bord.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.varAccesEntree = tk.IntVar(value=1)
        self.__choixAcces(entree, self.varAccesEntree)
        ttk.Button(entree, text="Entrer dans le parking  →", style="Accent.TButton",
                   command=self.seGarer).pack(fill="x")

        # le ticket ressemble à un vrai ticket de parking
        ticket = tk.Frame(entree, bg="#fff8e1", highlightthickness=2, highlightbackground=JAUNE,
                          padx=16, pady=14)
        ticket.pack(fill="x", pady=(22, 0))
        tk.Label(ticket, text="DREAMPARK · TICKET", bg="#fff8e1", fg="#9a6b00",
                 font=(self.police, 10, "bold")).pack()
        tk.Label(ticket, text="- - - - - - - - - - - - - - - - - - - -", bg="#fff8e1",
                 fg="#e0c070").pack()
        self.labelTicket = tk.Label(ticket, text="aucun", bg="#fff8e1", fg=TEXTE,
                                    font=("Courier", 20, "bold"))
        self.labelTicket.pack(pady=4)
        tk.Label(ticket, text="dernier ticket délivré", bg="#fff8e1", fg="#9a6b00",
                 font=(self.police, 9)).pack()

        sortie = self.__carte(page, "Reprendre ma voiture", "Un super-abonné, ou une voiture garée chez\n"
                                                            "le partenaire, sort sans ticket.")
        sortie.bord.pack(side="left", fill="both", expand=True)
        self.varAccesSortie = tk.IntVar(value=1)
        self.__choixAcces(sortie, self.varAccesSortie)
        ttk.Label(sortie, text="Ticket (ex. A1-AB123CD-0930)", style="Gris.TLabel").pack(anchor="w")
        self.varTicket = tk.StringVar()
        ttk.Entry(sortie, textvariable=self.varTicket, font=("Courier", 14)).pack(fill="x", pady=(2, 12))
        ttk.Button(sortie, text="Reprendre la voiture  ←", style="Accent.TButton",
                   command=self.sortir).pack(fill="x")

    def __creerPageServices(self, page):
        """Maintenance, entretien et livraison (réservés aux abonnés)."""
        gauche = self.__carte(page, "Demander un service", "Réservé aux abonnés.")
        gauche.bord.pack(side="left", fill="y", padx=(0, 12))
        self.varService = tk.StringVar(value="maintenance")
        for valeur, texte in [("maintenance", "Maintenance"), ("entretien", "Entretien"),
                              ("livraison", "Livraison à une adresse")]:
            ttk.Radiobutton(gauche, text=texte, value=valeur, variable=self.varService).pack(anchor="w", pady=2)

        livraison = ttk.Frame(gauche)
        livraison.pack(fill="x", pady=10)
        ttk.Label(livraison, text="Date (jj/mm/aaaa)", style="Gris.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(livraison, text="Heure", style="Gris.TLabel").grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.champDate = ttk.Entry(livraison, width=14)
        self.champDate.insert(0, datetime.now().strftime("%d/%m/%Y"))
        self.champDate.grid(row=1, column=0, sticky="we", pady=(2, 6))
        self.champHeure = ttk.Spinbox(livraison, from_=0, to=23, width=5)
        self.champHeure.set(18)
        self.champHeure.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=(2, 6))
        ttk.Label(livraison, text="Adresse", style="Gris.TLabel").grid(row=2, column=0, sticky="w")
        self.champAdresse = ttk.Entry(livraison, width=30)
        self.champAdresse.grid(row=3, column=0, columnspan=2, sticky="we", pady=(2, 0))
        self.champsLivraison = [self.champDate, self.champHeure, self.champAdresse]
        # les champs s'activent dès que le choix du service change
        self.varService.trace_add("write", lambda *args: self.__activerChampsLivraison())

        ttk.Button(gauche, text="Demander le service", style="Accent.TButton",
                   command=self.demanderService).pack(fill="x", pady=(4, 6))
        ttk.Button(gauche, text="Modifier la livraison en attente",
                   command=self.modifierLivraison).pack(fill="x")
        ttk.Label(gauche, text="Changer la date, l'heure ou l'adresse,\ncomme sur simple coup de fil.",
                  style="Gris.TLabel").pack(anchor="w", pady=(6, 0))
        self.__activerChampsLivraison()

        droite = self.__carte(page, "Services en attente", "Ceux du client sélectionné.")
        droite.bord.pack(side="left", fill="both", expand=True)
        self.listeServices = tk.Listbox(droite, height=10, relief="flat", bd=0, highlightthickness=0,
                                        bg="#f7f8fc", fg=TEXTE, font=(self.police, 11),
                                        selectbackground="#e6e6fb", selectforeground=TEXTE,
                                        activestyle="none")
        self.listeServices.pack(fill="both", expand=True)
        ttk.Button(droite, text="Réaliser les services en attente", style="Accent.TButton",
                   command=self.realiserServices).pack(fill="x", pady=(10, 0))

    def __creerPageStatistiques(self, page):
        """Chiffres clés, passages sur une période, éditions et graphiques."""
        ligne = tk.Frame(page, bg=FOND)
        ligne.pack(fill="x", pady=(0, 12))
        self.kpiStatPassages = self.__indicateur(ligne, "Passages", ACCENT)
        self.kpiStatDuree = self.__indicateur(ligne, "Durée moyenne", LIBRE)
        self.kpiStatOccupation = self.__indicateur(ligne, "Occupation", JAUNE)
        self.kpiStatReguliers = self.__indicateur(ligne, "Clients réguliers", ORANGE)

        outils = self.__carte(page)
        outils.bord.pack(fill="x", pady=(0, 12))
        ttk.Label(outils, text="Passages du").pack(side="left")
        aujourdhui = datetime.now().strftime("%d/%m/%Y")
        self.champDebut = ttk.Entry(outils, width=11)
        self.champDebut.insert(0, aujourdhui)
        self.champDebut.pack(side="left", padx=6)
        ttk.Label(outils, text="au").pack(side="left")
        self.champFin = ttk.Entry(outils, width=11)
        self.champFin.insert(0, aujourdhui)
        self.champFin.pack(side="left", padx=6)
        ttk.Button(outils, text="Compter", command=self.compterPassages).pack(side="left", padx=4)
        self.labelPeriode = tk.Label(outils, text="", bg=CARTE, fg=TEXTE, font=(self.police, 11, "bold"))
        self.labelPeriode.pack(side="left", padx=8)

        bas = tk.Frame(page, bg=FOND)
        bas.pack(fill="both", expand=True)
        bas.columnconfigure((0, 1, 2), weight=1, uniform="col")
        bas.rowconfigure(0, weight=1)
        jours = self.__carte(bas, "Passages par jour")
        jours.bord.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.graphJours = tk.Canvas(jours, bg=CARTE, highlightthickness=0, height=200)
        self.graphJours.pack(fill="both", expand=True)
        services = self.__carte(bas, "Services demandés")
        services.bord.grid(row=0, column=1, sticky="nsew", padx=(0, 12))
        self.graphServices = tk.Canvas(services, bg=CARTE, highlightthickness=0, height=200)
        self.graphServices.pack(fill="both", expand=True)
        rapport = self.__carte(bas, "Rapport complet")
        rapport.bord.grid(row=0, column=2, sticky="nsew")
        # boutons d'édition en bas de la carte (placés avant le texte pour rester visibles)
        editions = ttk.Frame(rapport)
        editions.pack(side="bottom", fill="x", pady=(8, 0))
        for colonne, (texte, format, extension) in enumerate([("Texte", "texte", ".txt"),
                                                             ("HTML", "html", ".html"),
                                                             ("SVG", "image", ".svg")]):
            editions.columnconfigure(colonne, weight=1, uniform="bouton")
            ttk.Button(editions, text=f"⤓ {texte}", padding=(4, 8),
                       command=lambda f=format, x=extension: self.editerStatistiques(f, x)
                       ).grid(row=0, column=colonne, sticky="ew", padx=2)
        self.texteStats = tk.Text(rapport, font=("Courier", 10), state="disabled", relief="flat",
                                  bg="#f7f8fc", fg=TEXTE, wrap="word", width=10, height=10,
                                  bd=0, padx=8, pady=6)
        self.texteStats.pack(fill="both", expand=True)
        for canvas in (self.graphJours, self.graphServices):
            canvas.bind("<Configure>", lambda e: self.__dessinerGraphiques())

    def __creerJournal(self, parent):
        """Zone du bas, façon terminal : tous les messages renvoyés par le contrôleur."""
        cadre = tk.Frame(parent, bg="#0f1428", padx=12, pady=8)
        cadre.pack(side="bottom", fill="x", padx=20, pady=(0, 16))
        tk.Label(cadre, text="JOURNAL", bg="#0f1428", fg="#7d84a8",
                 font=(self.police, 9, "bold")).pack(anchor="w")
        self.texteJournal = tk.Text(cadre, height=4, state="disabled", wrap="word", relief="flat",
                                    bg="#0f1428", fg="#d6dbf0", font=("Courier", 11),
                                    bd=0, highlightthickness=0)
        defil = ttk.Scrollbar(cadre, command=self.texteJournal.yview)
        self.texteJournal.config(yscrollcommand=defil.set)
        defil.pack(side="right", fill="y")
        self.texteJournal.pack(fill="x")
        self.texteJournal.tag_config("erreur", foreground="#ff7b7b")
        self.texteJournal.tag_config("ok", foreground="#4ade80")
        self.texteJournal.tag_config("heure", foreground="#5c6390")

    # Affichage

    def afficherPage(self, nom):
        """Montre la page demandée et allume son entrée dans le menu."""
        self.pageActive = nom
        self.pages[nom].tkraise()
        for n, bouton in self.boutonsMenu.items():
            actif = n == nom
            bouton.config(bg=ACCENT if actif else MENU, fg="white" if actif else "#c9cde3",
                          font=(self.police, 12, "bold" if actif else "normal"))
        self.titrePage.config(text=nom)
        self.sousTitrePage.config(text=SOUS_TITRES[nom])

    def journal(self, message, reussi=None):
        """
        Ajoute une ligne au journal.

        :param reussi: True (vert), False (rouge) ou None (couleur normale)
        """
        tag = {True: "ok", False: "erreur"}.get(reussi, "")
        self.texteJournal.config(state="normal")
        self.texteJournal.insert("end", f"{datetime.now():%H:%M:%S}  ", "heure")
        self.texteJournal.insert("end", f"{message}\n", tag)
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
                                                "(ou créez-en un dans la page « Clients »).")
        return client

    def rafraichir(self):
        """Met à jour tout ce qui est affiché à partir du contrôleur."""
        # liste des clients (en haut et dans le tableau)
        indice = self.choixClient.current()
        noms = [f"{c.nom} ({c.maVoiture.immatriculation})" for c in self.ctrl.clients]
        self.choixClient["values"] = noms
        if noms:
            self.choixClient.current(indice if 0 <= indice < len(noms) else 0)
        else:
            self.varClient.set("")

        self.tableClients.delete(*self.tableClients.get_children())
        for i, c in enumerate(self.ctrl.clients):
            statut = self.ctrl.statut(c)
            tags = ["pair"] if i % 2 else []
            if self.ctrl.estRegulier(c):
                statut += " (régulier)"
                tags.append("regulier")
            self.tableClients.insert("", "end", iid=str(i), tags=tags, values=(
                c.nom, c.maVoiture.immatriculation, statut, self.ctrl.lieu(c),
                len(self.ctrl.servicesEnAttente(c))))
        if 0 <= self.choixClient.current() < len(self.ctrl.clients):
            self.tableClients.selection_set(str(self.choixClient.current()))

        client = self.clientSelectionne()
        if client is None:
            self.badgeStatut.config(text="aucun", bg="#eef0f6", fg=GRIS)
            self.infoClient.config(text="Créez un client pour commencer.")
        else:
            statut = self.ctrl.statut(client)
            couleurs = {"non abonné": ("#eef0f6", GRIS), "abonné": ("#e6e6fb", ACCENT),
                        "super abonné": ("#fff3cc", "#9a6b00")}
            fond, texte = couleurs[statut]
            self.badgeStatut.config(text=statut, bg=fond, fg=texte)
            self.infoClient.config(text=f"Voiture : {self.ctrl.lieu(client)}")
            ticket = self.tickets.get(client.maVoiture.immatriculation, "")
            self.varTicket.set(ticket if self.ctrl.estDejaGare(client) else "")

        # formules d'abonnement
        self.choixFormule["values"] = [
            f"{ab.libelle} ({ab.prix} €)" + (" : pack garanti" if ab.estPackGar else "")
            for ab in self.ctrl.abonnements]
        if self.ctrl.abonnements and self.choixFormule.current() < 0:
            self.choixFormule.current(0)

        # panneaux, plan et chiffres clés
        for label, texte in zip(self.panneaux, self.ctrl.panneaux()):
            label.config(text=texte)
        self.__dessinerPlan()
        partenaire = self.ctrl.voituresPartenaire()
        self.labelPartenaire.config(
            text=f"{len(partenaire)} voiture(s) garée(s)" + (f" : {', '.join(partenaire)}" if partenaire
                                                             else ""))
        stats = self.ctrl.statistiques()
        libres = len([1 for _, estLibre in stats["places"] if estLibre])
        occupation = f"{stats['tauxOccupation'] * 100:.0f} %"
        self.kpiLibres.config(text=f"{libres} / {len(stats['places'])}")
        self.kpiOccupation.config(text=occupation)
        self.kpiPassages.config(text=str(stats["nbPassages"]))
        self.kpiPartenaire.config(text=str(len(partenaire)))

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
                self.listeServices.insert("end", "  " + self.__decrireService(service))

        # statistiques
        self.kpiStatPassages.config(text=str(stats["nbPassages"]))
        self.kpiStatDuree.config(text=self.__dureeCourte(stats["dureeMoyenne"]))
        self.kpiStatOccupation.config(text=occupation)
        self.kpiStatReguliers.config(text=str(len(stats["clientsReguliers"])))
        self.texteStats.config(state="normal")
        self.texteStats.delete("1.0", "end")
        self.texteStats.insert("1.0", EditionTexte().contenu(stats))
        self.texteStats.config(state="disabled")
        self.__dessinerGraphiques(stats)

    @staticmethod
    def __dureeCourte(minutes):
        """:return: une durée en minutes écrite court, par exemple « 1 h 05 » (str)"""
        if minutes is None:
            return "-"
        heures, minutes = divmod(round(minutes), 60)
        return f"{heures} h {minutes:02d}" if heures else f"{minutes} min"

    def __decrireService(self, service):
        """:return: une ligne lisible pour un service en attente (str)"""
        nom = type(service).__name__
        if hasattr(service, "adresse"):
            jour = service.dateLivraison
            if hasattr(jour, "strftime"):
                jour = jour.strftime("%d/%m/%Y")
            return f"{nom} le {jour} à {service.heure}h : {service.adresse}"
        return f"{nom} (demande du {service.dateDemande:%d/%m/%Y à %H:%M})"

    def __dessinerVoiture(self, c, x, y, largeur, couleur):
        """Petite voiture vue de côté, centrée en x, posée sur la ligne y."""
        l = min(largeur * 0.55, 70)
        rectangleArrondi(c, x - l / 2, y - 14, x + l / 2, y, rayon=6, fill=couleur, outline="")
        rectangleArrondi(c, x - l / 4, y - 24, x + l / 4, y - 10, rayon=6, fill=couleur, outline="")
        c.create_rectangle(x - l / 4 + 4, y - 21, x + l / 4 - 4, y - 14, fill="#ffd1d1", outline="")
        for roue in (x - l / 3, x + l / 3):
            c.create_oval(roue - 6, y - 6, roue + 6, y + 6, fill="#2b2f45", outline="white", width=2)

    def __dessinerPlan(self):
        """Dessine une rangée de places par niveau, avec une allée devant."""
        c = self.plan
        c.delete("all")
        niveaux = {}
        for place in self.ctrl.plan():
            niveaux.setdefault(place["niveau"], []).append(place)
        if not niveaux:
            return
        largeurDispo = max(c.winfo_width(), 500)
        hauteurDispo = max(c.winfo_height(), 200)
        nbColonnes = max(len(p) for p in niveaux.values())
        gauche, marge, allee, espace = 80, 12, 22, 12
        largeur = min(170, (largeurDispo - gauche - 10 - marge * nbColonnes) // nbColonnes)
        # les places rétrécissent si la fenêtre est petite
        hauteur = (hauteurDispo - len(niveaux) * (8 + allee + espace)) // len(niveaux)
        hauteur = max(70, min(110, hauteur))
        p = self.police
        for ligne, (niveau, places) in enumerate(niveaux.items()):
            y = 4 + ligne * (hauteur + 8 + allee + espace)
            # pastille avec la lettre du niveau
            c.create_oval(14, y + hauteur / 2 - 22, 58, y + hauteur / 2 + 22, fill="#eceefa", outline="")
            c.create_text(36, y + hauteur / 2, text=niveau, fill=ACCENT, font=(p, 18, "bold"))
            for colonne, place in enumerate(places):
                x = gauche + colonne * (largeur + marge)
                libre = place["estLibre"]
                couleur = LIBRE if libre else OCCUPEE
                rectangleArrondi(c, x, y, x + largeur, y + hauteur, rayon=14,
                                 fill=LIBRE_FOND if libre else OCCUPEE_FOND, outline=couleur, width=2)
                c.create_text(x + 12, y + 16, text=place["idPlace"], anchor="w", fill=TEXTE,
                              font=(p, 13, "bold"))
                c.create_text(x + largeur - 10, y + 16, anchor="e", fill=GRIS, font=(p, 9),
                              text=f"{place['longueur']:.1f}×{place['hauteur']:.1f} m")
                milieu = x + largeur / 2
                if libre:
                    c.create_text(milieu, y + hauteur / 2 + 8, text="LIBRE", fill=LIBRE,
                                  font=(p, 13, "bold"))
                else:
                    self.__dessinerVoiture(c, milieu, y + hauteur - 24, largeur, OCCUPEE)
                    c.create_text(milieu, y + hauteur - 9, text=place["immat"], fill=TEXTE,
                                  font=("Courier", 10, "bold"))
            # l'allée devant les places, avec ses pointillés jaunes
            yAllee = y + hauteur + 8
            fin = gauche + len(places) * (largeur + marge) - marge
            c.create_rectangle(gauche, yAllee, fin, yAllee + allee, fill=ROUTE, outline="")
            c.create_line(gauche + 10, yAllee + allee / 2, fin - 10, yAllee + allee / 2,
                          fill="#f5d76e", dash=(10, 8), width=2)

    def __dessinerBarres(self, c, valeurs, couleurs):
        """
        Petit diagramme en barres sur un canvas.

        :param valeurs: liste de (étiquette, nombre)
        :param couleurs: une couleur par barre (on recommence au début s'il en manque)
        """
        c.delete("all")
        largeurDispo, hauteurDispo = max(c.winfo_width(), 200), max(c.winfo_height(), 160)
        if not valeurs or max(v for _, v in valeurs) == 0:
            c.create_text(largeurDispo / 2, hauteurDispo / 2, text="Pas encore de données",
                          fill=GRIS, font=(self.police, 11))
            return
        haut, bas = 22, 30
        maximum = max(v for _, v in valeurs)
        pas = largeurDispo / len(valeurs)
        epaisseur = min(48, pas * 0.6)
        y = hauteurDispo - bas
        for i, (etiquette, valeur) in enumerate(valeurs):
            x = pas * i + pas / 2
            h = max((hauteurDispo - haut - bas) * valeur / maximum, 8)
            c.create_rectangle(x - epaisseur / 2, y - h, x + epaisseur / 2, y,
                               fill=couleurs[i % len(couleurs)], outline="")
            c.create_text(x, y - h - 10, text=str(valeur), fill=TEXTE, font=(self.police, 10, "bold"))
            c.create_text(x, y + 14, text=etiquette, fill=GRIS, font=(self.police, 9))
        c.create_line(0, y, largeurDispo, y, fill=BORD)

    def __dessinerGraphiques(self, stats=None):
        """Redessine les deux graphiques de la page Statistiques."""
        stats = stats or self.ctrl.statistiques()
        jours = list(stats["passagesParJour"].items())[-7:]  # les 7 derniers jours avec des passages
        self.__dessinerBarres(self.graphJours, [(f"{j:%d/%m}", n) for j, n in jours], [ACCENT])
        demandes = stats["activiteParService"]
        self.__dessinerBarres(self.graphServices, list(demandes.items()), [LIBRE, JAUNE, ORANGE])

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
            reponse = BorneDialogue(self.racine, textes, self.ctrl.abonnements, numAcces).resultat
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
            self.labelPeriode.config(text="Date invalide, exemple : 25/12/2026", fg=ROUGE)
            return
        try:
            nb = self.ctrl.nbPassagesPeriode(debut, fin)
        except ValueError as e:
            self.labelPeriode.config(text=str(e), fg=ROUGE)
            return
        self.labelPeriode.config(text=f"{nb} passage(s)", fg=ACCENT)

    def editerStatistiques(self, format, extension):
        """Enregistre les statistiques dans un fichier choisi par l'utilisateur."""
        chemin = filedialog.asksaveasfilename(
            parent=self.racine, title="Éditer les statistiques", defaultextension=extension,
            initialfile=f"statistiques{extension}", filetypes=[(format, f"*{extension}")])
        if not chemin:
            return
        try:
            self.journal(f"Fichier créé : {editer(format, self.ctrl.statistiques(), chemin)}", True)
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

    def __init__(self, parent, textes, abonnements, numAcces=1):
        """
        :param textes: ce que la borne affiche (list de str, fournie par le contrôleur)
        :param abonnements: les formules proposées (list d'Abonnement)
        :param numAcces: numéro de l'accès, écrit en haut de la borne
        """
        self.resultat = None
        self.abonnements = abonnements
        police = choisirPolice(parent)
        self.fenetre = tk.Toplevel(parent, bg=MENU)
        self.fenetre.title("Borne à tickets")
        self.fenetre.transient(parent)
        self.fenetre.resizable(False, False)

        # l'écran de la borne : un bandeau sombre puis une carte blanche
        tk.Label(self.fenetre, text=f"BORNE À TICKETS · ACCÈS {numAcces}", bg=MENU, fg="#7d84a8",
                 font=(police, 10, "bold")).pack(anchor="w", padx=20, pady=(16, 0))
        tk.Label(self.fenetre, text="Bienvenue à DreamPark", bg=MENU, fg="white",
                 font=(police, 18, "bold")).pack(anchor="w", padx=20, pady=(0, 12))
        cadre = ttk.Frame(self.fenetre, padding=18)
        cadre.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        for texte in textes:
            ttk.Label(cadre, text=texte, wraplength=400, style="Gris.TLabel").pack(anchor="w", pady=2)

        ttk.Label(cadre, text="Mode de paiement", font=(police, 12, "bold")).pack(anchor="w", pady=(12, 4))
        self.varPaiement = tk.StringVar(value="CB")
        ttk.Radiobutton(cadre, text="Carte bancaire", value="CB", variable=self.varPaiement).pack(anchor="w")
        ttk.Radiobutton(cadre, text="Espèces", value="espèces", variable=self.varPaiement).pack(anchor="w")

        ttk.Label(cadre, text="Prendre un abonnement ?", font=(police, 12, "bold")).pack(anchor="w", pady=(12, 4))
        self.choix = ttk.Combobox(cadre, state="readonly", width=36, values=
                                  ["Non merci"] + [f"{ab.libelle} ({ab.prix} €)" for ab in abonnements])
        self.choix.current(0)
        self.choix.pack(anchor="w", fill="x")

        boutons = ttk.Frame(cadre)
        boutons.pack(fill="x", pady=(16, 0))
        ttk.Button(boutons, text="Annuler", command=self.fenetre.destroy).pack(side="right")
        ttk.Button(boutons, text="Valider et prendre le ticket", style="Accent.TButton",
                   command=self.valider).pack(side="right", padx=8)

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
