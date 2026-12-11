"""
Dessins de l'interface graphique sur des Canvas : plan du parking et graphiques.

Ce sont de simples fonctions : elles reçoivent un canvas et des données déjà
préparées par le contrôleur, et ne font que dessiner.
"""

from vue.theme import (rectangleArrondi, TEXTE, GRIS, BORD, ACCENT, LIBRE, LIBRE_FOND,
                       OCCUPEE, OCCUPEE_FOND, ROUTE)


def dessinerVoiture(c, x, y, largeur, couleur):
    """Petite voiture vue de côté, centrée en x, posée sur la ligne y."""
    l = min(largeur * 0.55, 70)
    rectangleArrondi(c, x - l / 2, y - 14, x + l / 2, y, rayon=6, fill=couleur, outline="")
    rectangleArrondi(c, x - l / 4, y - 24, x + l / 4, y - 10, rayon=6, fill=couleur, outline="")
    c.create_rectangle(x - l / 4 + 4, y - 21, x + l / 4 - 4, y - 14, fill="#ffd1d1", outline="")
    for roue in (x - l / 3, x + l / 3):
        c.create_oval(roue - 6, y - 6, roue + 6, y + 6, fill="#2b2f45", outline="white", width=2)


def dessinerPlan(c, places, police):
    """
    Dessine une rangée de places par niveau, avec une allée devant.

    :param places: la liste renvoyée par ControleurParking.plan()
    :param police: nom de la police du texte
    """
    c.delete("all")
    niveaux = {}
    for place in places:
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
    p = police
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
                dessinerVoiture(c, milieu, y + hauteur - 24, largeur, OCCUPEE)
                c.create_text(milieu, y + hauteur - 9, text=place["immat"], fill=TEXTE,
                              font=("Courier", 10, "bold"))
        # l'allée devant les places, avec ses pointillés jaunes
        yAllee = y + hauteur + 8
        fin = gauche + len(places) * (largeur + marge) - marge
        c.create_rectangle(gauche, yAllee, fin, yAllee + allee, fill=ROUTE, outline="")
        c.create_line(gauche + 10, yAllee + allee / 2, fin - 10, yAllee + allee / 2,
                      fill="#f5d76e", dash=(10, 8), width=2)


def dessinerBarres(c, valeurs, couleurs, police):
    """
    Petit diagramme en barres sur un canvas.

    :param valeurs: liste de (étiquette, nombre)
    :param couleurs: une couleur par barre (on recommence au début s'il en manque)
    :param police: nom de la police du texte
    """
    c.delete("all")
    largeurDispo, hauteurDispo = max(c.winfo_width(), 200), max(c.winfo_height(), 160)
    if not valeurs or max(v for _, v in valeurs) == 0:
        c.create_text(largeurDispo / 2, hauteurDispo / 2, text="Pas encore de données",
                      fill=GRIS, font=(police, 11))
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
        c.create_text(x, y - h - 10, text=str(valeur), fill=TEXTE, font=(police, 10, "bold"))
        c.create_text(x, y + 14, text=etiquette, fill=GRIS, font=(police, 9))
    c.create_line(0, y, largeurDispo, y, fill=BORD)
