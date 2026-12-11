"""
Édition des statistiques sous plusieurs formats (texte, HTML, image SVG).

Ces classes font partie de la vue (MVC) : elles ne calculent rien, elles mettent
en forme le dictionnaire de statistiques préparé par ControleurParking.statistiques().
"""
from datetime import datetime
from html import escape


class Edition:
    """
    Classe mère des éditions : un format de document = une sous-classe.

    stats est un dictionnaire avec les clés nbPassages, passagesParJour,
    dureeMoyenne, tauxOccupation, clientsReguliers, seuilRegulier,
    activiteParService, servicesEffectues, passagesPartenaire,
    passagesParVoiture et places.
    """

    extension = ""

    def contenu(self, stats):
        """:return: le texte du document (str). À redéfinir dans chaque sous-classe."""
        raise NotImplementedError

    def editer(self, stats, chemin):
        """
        Écrit le document dans un fichier.

        :param stats: le dictionnaire de statistiques
        :param chemin: chemin du fichier à créer
        :return: le chemin du fichier écrit
        :raises OSError: si le fichier ne peut pas être écrit
        """
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(self.contenu(stats))
        return chemin


def _duree(stats):
    """:return: la durée moyenne lisible, par exemple « 1 h 30 min » (str)"""
    d = stats["dureeMoyenne"]
    if d is None:
        return "aucun passage terminé"
    heures, minutes = divmod(round(d), 60)
    return f"{heures} h {minutes:02d} min" if heures else f"{minutes} min"


def _taux(stats):
    """:return: le taux d'occupation en pourcentage (str)"""
    return f"{stats['tauxOccupation'] * 100:.0f} %"


def _resume(stats):
    """:return: les lignes du résumé, (libellé, valeur) (list)"""
    return [("Passages à DreamPark", stats["nbPassages"]),
            ("Voitures garées au parking partenaire (pack garantie)", stats["passagesPartenaire"]),
            ("Durée moyenne de stationnement", _duree(stats)),
            ("Taux d'occupation actuel", _taux(stats))]


def _services(stats):
    """:return: une ligne par service : (service, demandés, réalisés) (list)"""
    return [(service, nb, stats["servicesEffectues"].get(service, 0))
            for service, nb in stats["activiteParService"].items()]


def _horodatage():
    """:return: la date et l'heure de l'édition (str)"""
    return datetime.now().strftime("%d/%m/%Y à %H:%M")


class EditionTexte(Edition):
    """Rapport en texte brut, aussi utilisé pour l'affichage à l'écran."""

    extension = ".txt"

    def contenu(self, stats):
        lignes = ["DreamPark : statistiques", f"Édité le {_horodatage()}", ""]
        lignes += [f"{libelle} : {valeur}" for libelle, valeur in _resume(stats)]

        lignes += ["", "Passages par jour :"]
        lignes += [f"  {jour.strftime('%d/%m/%Y')} : {nb}"
                   for jour, nb in stats["passagesParJour"].items()] or ["  aucun"]

        lignes += ["", "Activité par service (demandés / réalisés) :"]
        lignes += [f"  {service} : {demandes} / {realises}"
                   for service, demandes, realises in _services(stats)]

        lignes += ["", "Trace de passage par voiture (DreamPark / partenaire) :"]
        lignes += [f"  {immat} : {nb} / {nbPart}"
                   for immat, nb, nbPart in stats["passagesParVoiture"]] or ["  aucune"]

        lignes += ["", f"Clients réguliers (au moins {stats['seuilRegulier']} passages) "
                       "à qui proposer un abonnement :"]
        lignes += [f"  {nom}" for nom in stats["clientsReguliers"]] or ["  aucun"]
        return "\n".join(lignes) + "\n"


class EditionHTML(Edition):
    """Page HTML avec des tableaux, lisible dans un navigateur."""

    extension = ".html"

    STYLE = ("body{font-family:sans-serif;max-width:760px;margin:2em auto;color:#222}"
             "h1{color:#1a4d8f}table{border-collapse:collapse;width:100%;margin-bottom:1em}"
             "th,td{border:1px solid #ccc;padding:4px 8px;text-align:left}"
             "th{background:#e8eef7}td.nb{text-align:right}")

    def contenu(self, stats):
        def tableau(titre, entetes, lignes):
            tete = "".join(f"<th>{escape(e)}</th>" for e in entetes)
            corps = "".join(
                "<tr>" + "".join(
                    f'<td class="nb">{v}</td>' if isinstance(v, (int, float))
                    else f"<td>{escape(str(v))}</td>" for v in ligne) + "</tr>\n"
                for ligne in lignes)
            if not lignes:
                corps = f'<tr><td colspan="{len(entetes)}">aucun</td></tr>\n'
            return f"<h2>{titre}</h2>\n<table>\n<tr>{tete}</tr>\n{corps}</table>\n"

        jours = [(j.strftime("%d/%m/%Y"), nb) for j, nb in stats["passagesParJour"].items()]
        clients = "".join(f"<li>{escape(nom)}</li>" for nom in stats["clientsReguliers"]) \
            or "<li>aucun</li>"
        return ("<!DOCTYPE html>\n<html lang=\"fr\">\n<head>\n<meta charset=\"utf-8\">\n"
                "<title>DreamPark : statistiques</title>\n"
                f"<style>{self.STYLE}</style>\n</head>\n<body>\n"
                "<h1>DreamPark : statistiques</h1>\n"
                f"<p>Édité le {_horodatage()}</p>\n"
                + tableau("Résumé", ["Indicateur", "Valeur"], _resume(stats))
                + tableau("Passages par jour", ["Jour", "Passages"], jours)
                + tableau("Activité par service", ["Service", "Demandés", "Réalisés"],
                          _services(stats))
                + tableau("Trace de passage par voiture",
                          ["Immatriculation", "DreamPark", "Parking partenaire"],
                          stats["passagesParVoiture"])
                + f"<h2>Clients réguliers (au moins {stats['seuilRegulier']} passages)</h2>\n"
                + f"<ul>{clients}</ul>\n</body>\n</html>\n")


class EditionImage(Edition):
    """Plan du parking en image SVG : places libres en vert, occupées en rouge."""

    extension = ".svg"
    VERT = "#2e7d32"
    ROUGE = "#c62828"
    LARGEUR, HAUTEUR, MARGE = 60, 40, 10
    HAUT = 40   # place réservée au titre
    BAS = 30    # place réservée à la légende

    def contenu(self, stats):
        # une ligne par niveau (la lettre de l'idPlace), une colonne par place
        niveaux = {}
        for idPlace, estLibre in stats["places"]:
            niveaux.setdefault(idPlace[0], []).append((idPlace, estLibre))
        nbColonnes = max((len(p) for p in niveaux.values()), default=0)
        w = max(self.MARGE + nbColonnes * (self.LARGEUR + self.MARGE) + 30, 260)
        h = self.HAUT + len(niveaux) * (self.HAUTEUR + self.MARGE) + self.BAS
        formes = [f'<rect width="{w}" height="{h}" fill="white"/>',
                  f'<text x="{self.MARGE}" y="24" font-family="sans-serif" font-size="16">'
                  f'DreamPark : plan du parking ({_taux(stats)} occupé)</text>']
        for ligne, (niveau, places) in enumerate(niveaux.items()):
            y = self.HAUT + ligne * (self.HAUTEUR + self.MARGE)
            formes.append(f'<text x="{self.MARGE}" y="{y + self.HAUTEUR // 2 + 5}" '
                          f'font-family="sans-serif">{escape(niveau)}</text>')
            for colonne, (idPlace, estLibre) in enumerate(places):
                x = self.MARGE + 30 + colonne * (self.LARGEUR + self.MARGE)
                couleur = self.VERT if estLibre else self.ROUGE
                formes.append(f'<rect class="place" x="{x}" y="{y}" width="{self.LARGEUR}" '
                              f'height="{self.HAUTEUR}" fill="{couleur}"/>')
                formes.append(f'<text x="{x + self.LARGEUR // 2}" y="{y + self.HAUTEUR // 2 + 5}" '
                              f'text-anchor="middle" font-family="sans-serif" '
                              f'fill="white">{escape(idPlace)}</text>')
        y = h - self.BAS + 10
        formes.append(f'<rect x="{self.MARGE}" y="{y}" width="12" height="12" '
                      f'fill="{self.VERT}"/>')
        formes.append(f'<text x="{self.MARGE + 18}" y="{y + 11}" font-family="sans-serif" '
                      f'font-size="12">libre</text>')
        formes.append(f'<rect x="{self.MARGE + 70}" y="{y}" width="12" '
                      f'height="12" fill="{self.ROUGE}"/>')
        formes.append(f'<text x="{self.MARGE + 88}" y="{y + 11}" font-family="sans-serif" '
                      f'font-size="12">occupée</text>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">\n'
                + "\n".join(formes) + "\n</svg>\n")


# un format = une classe ; c'est ici, dans la vue, que l'on choisit laquelle utiliser
EDITIONS = {"texte": EditionTexte, "html": EditionHTML, "image": EditionImage}


def editer(format, stats, chemin):
    """
    Édite les statistiques dans un fichier, au format demandé.

    :param format: "texte", "html" ou "image"
    :param stats: le dictionnaire renvoyé par ControleurParking.statistiques()
    :param chemin: chemin du fichier à créer
    :return: le chemin du fichier écrit
    :raises ValueError: si le format est inconnu
    :raises OSError: si le fichier ne peut pas être écrit
    """
    if format not in EDITIONS:
        raise ValueError(f"Format inconnu : {format}")
    return EDITIONS[format]().editer(stats, chemin)
