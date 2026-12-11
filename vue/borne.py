"""
Fenêtre de la borne à tickets (interface graphique).
"""

import tkinter as tk
from tkinter import ttk

from vue.theme import choisirPolice, MENU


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
