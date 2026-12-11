"""
Thème de l'interface graphique : couleurs, police et style des widgets ttk.

On garde tout ici pour pouvoir changer l'apparence sans toucher au reste de la vue.
"""

from tkinter import ttk, font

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


def appliquerTheme(racine, police):
    """Recolore le thème clam de ttk avec les couleurs de DreamPark."""
    p = police
    style = ttk.Style(racine)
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
