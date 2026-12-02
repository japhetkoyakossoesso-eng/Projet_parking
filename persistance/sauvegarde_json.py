"""
Sauvegarde et chargement de l'état complet du parking dans un fichier JSON.

Choix du format : un fichier texte JSON plutôt qu'une base de données.
Il se lit avec n'importe quel éditeur (pratique pour la maintenance), se garde
tel quel pour l'archivage, et n'a besoin que du module json de Python.

Ce qui est sauvegardé : les places, les formules d'abonnement, les voituriers,
les voitures, les clients (avec leurs contrats et leurs services) et tout
l'historique des passages (placements terminés et en cours), et les passages
dans le parking partenaire (voiture et dates seulement : il n'a pas de places).
L'état des places (libre ou occupée) n'est pas écrit : il se déduit des
placements en cours.

Les objets se référencent entre eux (un placement pointe vers une voiture et
une place, un contrat vers une formule...). Dans le fichier, ces liens sont
remplacés par un numéro : la position de l'objet dans sa liste
(par exemple "voiture": 0 pour la première voiture), ou l'identifiant de la
place ("A1") et le numéro du voiturier.
"""

import json
import os
from datetime import date, datetime

from modele.parking import Parking, Place, Placement, StationnementPartenaire, PARTENAIRE
from modele.client import Client, Voiture, Abonnement, Contrat
from modele.services import Maintenance, Entretien, Livraison, Voiturier

VERSION_FORMAT = 1  # à augmenter si la structure du fichier change


class SauvegardeJSON:
    """
    Écrit l'état du parking dans un fichier JSON et recrée un parking à partir de ce fichier.

    Exemple :
        SauvegardeJSON().sauvegarder(parking, clients, "dreampark.json")
        parking, clients = SauvegardeJSON().charger("dreampark.json")
    """

    # Sauvegarde

    def sauvegarder(self, parking, clients, chemin):
        """
        Écrit l'état du parking et de ses clients dans le fichier chemin.

        Le fichier est d'abord écrit à côté, puis renommé : si l'écriture échoue
        en cours de route, l'ancienne sauvegarde n'est pas abîmée.

        :param parking: le parking à sauvegarder (Parking)
        :param clients: les clients connus (list de Client)
        :param chemin: chemin du fichier à créer ; les dossiers manquants sont créés
        :return: le chemin du fichier écrit (str)
        :raises OSError: si le fichier ne peut pas être écrit
        """
        donnees = self.versDict(parking, clients)
        dossier = os.path.dirname(chemin)
        if dossier:
            os.makedirs(dossier, exist_ok=True)
        temporaire = chemin + ".tmp"
        with open(temporaire, "w", encoding="utf-8") as f:
            json.dump(donnees, f, ensure_ascii=False, indent=2)
        os.replace(temporaire, chemin)
        return chemin

    def versDict(self, parking, clients):
        """
        Traduit l'état du parking en un dictionnaire prêt à être écrit en JSON.

        :param parking: le parking (Parking)
        :param clients: les clients connus (list de Client)
        :return: un dictionnaire ne contenant que des types simples (dict)
        """
        # numéros des formules et des voitures, pour les liens
        abonnements = list(parking.mesAbonnements)
        for c in clients:
            for contrat in c.mesContrats:
                if contrat.abonnement not in abonnements:
                    abonnements.append(contrat.abonnement)

        placements = parking.historiquePassages()
        voitures = []
        for v in ([c.maVoiture for c in clients]
                  + [p.voiture for p in placements]
                  + [s.voiture for c in clients for s in c.mesServices]
                  + [s.voiture for s in parking.monPartenaire.mesStationnements]):
            if v is not None and not _contient(voitures, v):
                voitures.append(v)

        return {
            "version": VERSION_FORMAT,
            "dateSauvegarde": datetime.now().isoformat(),
            "parking": {
                "nbNiveaux": parking.nbNiveaux,
                "nbPlacesParNiveau": parking.nbPlacesParNiveau,
            },
            "places": [
                {"numero": p.numero, "niveau": p.niveau,
                 "longueur": p.longueur, "hauteur": p.hauteur}
                for p in parking.mesPlaces
            ],
            "abonnements": [
                {"libelle": ab.libelle, "prix": ab.prix, "estPackGar": ab.estPackGar,
                 "propose": _contient(parking.mesAbonnements, ab)}
                for ab in abonnements
            ],
            "voituriers": [{"numVoiturier": vt.numVoiturier} for vt in parking.mesVoituriers],
            "voitures": [
                {"immatriculation": v.immatriculation, "hauteur": v.hauteur,
                 "longueur": v.longueur, "estDansParking": v.estDansParking,
                 "lieuStationnement": v.lieuStationnement}
                for v in voitures
            ],
            "clients": [self._clientVersDict(c, voitures, abonnements) for c in clients],
            "placements": [
                {"voiture": _indice(voitures, p.voiture), "place": p.place.idPlace,
                 "dateDebut": _texte(p.dateDebut), "dateFin": _texte(p.dateFin),
                 "parService": p.parService}
                for p in placements
            ],
            "partenaire": [
                {"voiture": _indice(voitures, s.voiture),
                 "dateDebut": _texte(s.dateDebut), "dateFin": _texte(s.dateFin)}
                for s in parking.monPartenaire.mesStationnements
            ],
        }

    def _clientVersDict(self, c, voitures, abonnements):
        """:return: le dictionnaire d'un client, avec ses contrats et ses services"""
        return {
            "nom": c.nom,
            "adresse": c.adresse,
            "voiture": _indice(voitures, c.maVoiture),
            "contrats": [
                {"abonnement": _indice(abonnements, ct.abonnement),
                 "dateDebut": _texte(ct.dateDebut), "dateFin": _texte(ct.dateFin)}
                for ct in c.mesContrats
            ],
            "services": [self._serviceVersDict(s, voitures) for s in c.mesServices],
        }

    def _serviceVersDict(self, s, voitures):
        """:return: le dictionnaire d'un service (avec les champs de la livraison si besoin)"""
        d = {
            "type": type(s).__name__,
            "voiture": _indice(voitures, s.voiture),
            "dateDemande": _texte(s.dateDemande),
            "dateService": _texte(s.dateService),
            "rapport": s.rapport,
        }
        if isinstance(s, Livraison):
            d["dateLivraison"] = _texte(s.dateLivraison)
            d["heure"] = s.heure
            d["adresse"] = s.adresse
            d["voiturier"] = s.voiturier.numVoiturier
        return d

    # Chargement

    def charger(self, chemin):
        """
        Lit une sauvegarde et recrée le parking et ses clients.

        L'instance unique de Parking est remplacée par celle du fichier.
        Si le fichier est invalide, le parking en cours n'est pas modifié.

        :param chemin: chemin du fichier JSON
        :return: un couple (parking, clients) : (Parking, list de Client)
        :raises FileNotFoundError: si le fichier n'existe pas
        :raises ValueError: si le fichier n'est pas une sauvegarde DreamPark valide
        """
        with open(chemin, encoding="utf-8") as f:
            try:
                donnees = json.load(f)
            except json.JSONDecodeError as e:
                raise ValueError(f"le fichier n'est pas du JSON valide ({e})") from e
        return self.depuisDict(donnees)

    def depuisDict(self, donnees):
        """
        Recrée le parking et ses clients à partir d'un dictionnaire produit par versDict().

        :param donnees: le contenu de la sauvegarde (dict)
        :return: un couple (parking, clients)
        :raises ValueError: si la version est inconnue ou si les données sont incohérentes
        """
        if not isinstance(donnees, dict) or donnees.get("version") != VERSION_FORMAT:
            raise ValueError("ce fichier n'est pas une sauvegarde DreamPark (version inconnue)")
        ancien = Parking._instance  # remis en place si le chargement échoue
        Parking._reinitialiser()
        try:
            return self._reconstruire(donnees)
        except Exception as e:
            Parking._instance = ancien
            raise ValueError(f"sauvegarde incohérente ({type(e).__name__} : {e})") from e

    def _reconstruire(self, d):
        """Crée les objets dans l'ordre : parking et places, formules, voitures, passages, clients."""
        parking = Parking(d["parking"]["nbNiveaux"], d["parking"]["nbPlacesParNiveau"])
        for p in d["places"]:
            parking.ajouterPlace(Place(p["numero"], p["niveau"], p["longueur"], p["hauteur"]))

        abonnements = []
        for a in d["abonnements"]:
            ab = Abonnement(a["libelle"], a["prix"], a["estPackGar"])
            abonnements.append(ab)
            if a["propose"]:
                parking.addAbonnement(ab)

        voituriers = {}
        for vt in d["voituriers"]:
            voiturier = Voiturier(vt["numVoiturier"])
            parking.mesVoituriers.append(voiturier)
            voituriers[voiturier.numVoiturier] = voiturier

        voitures = [Voiture(v["immatriculation"], v["hauteur"], v["longueur"])
                    for v in d["voitures"]]

        # passages terminés d'abord (refermés tout de suite), puis ceux en cours
        ordre = sorted(d["placements"],
                       key=lambda p: (p["dateFin"] is None, _datetime(p["dateDebut"])))
        for p in ordre:
            place = parking.getPlace(p["place"])
            if place is None:
                raise ValueError(f"place {p['place']} inconnue")
            placement = Placement(voitures[p["voiture"]], place, p.get("parService", False))
            placement.dateDebut = _datetime(p["dateDebut"])
            if p["dateFin"] is not None:
                placement.partirPlace()
                placement.dateFin = _datetime(p["dateFin"])

        # parking partenaire (anciennes sauvegardes : déduit du lieu des voitures)
        partenaire = d.get("partenaire")
        if partenaire is None:
            partenaire = [{"voiture": i, "dateDebut": None, "dateFin": None}
                          for i, dv in enumerate(d["voitures"])
                          if dv["lieuStationnement"] == PARTENAIRE]
        for ds in partenaire:
            voiture = voitures[ds["voiture"]]
            stationnement = StationnementPartenaire(voiture)
            if ds["dateDebut"] is not None:
                stationnement.dateDebut = _datetime(ds["dateDebut"])
            stationnement.dateFin = _datetime(ds["dateFin"])
            parking.monPartenaire.mesStationnements.append(stationnement)

        for v, dv in zip(voitures, d["voitures"]):
            v.estDansParking = dv["estDansParking"]
            v.lieuStationnement = dv["lieuStationnement"]

        clients = []
        for dc in d["clients"]:
            c = Client(dc["nom"], dc["adresse"])
            c.maVoiture = _element(voitures, dc["voiture"])
            for dct in dc["contrats"]:
                contrat = Contrat(c, abonnements[dct["abonnement"]])
                contrat.dateDebut = _datetime(dct["dateDebut"])
                contrat.dateFin = _datetime(dct["dateFin"])
                c.mesContrats.append(contrat)
            for ds in dc["services"]:
                c.mesServices.append(self._creerService(ds, voitures, voituriers))
            clients.append(c)

        return parking, clients

    def _creerService(self, ds, voitures, voituriers):
        """:return: le service (Maintenance, Entretien ou Livraison) décrit par ds"""
        voiture = _element(voitures, ds["voiture"])
        if ds["type"] == "Maintenance":
            s = Maintenance(voiture)
        elif ds["type"] == "Entretien":
            s = Entretien(voiture)
        elif ds["type"] == "Livraison":
            num = ds["voiturier"]
            if num not in voituriers:
                voituriers[num] = Voiturier(num)
            s = Livraison(voiture, _date(ds["dateLivraison"]), ds["heure"],
                          ds["adresse"], voituriers[num])
        else:
            raise ValueError(f"type de service inconnu : {ds['type']}")
        s.dateDemande = _datetime(ds["dateDemande"])
        s.dateService = _datetime(ds["dateService"])
        s.rapport = ds["rapport"]
        return s



def _contient(liste, objet):
    """Vrai si objet (le même objet, pas une copie) est dans la liste."""
    return any(x is objet for x in liste)


def _indice(liste, objet):
    """:return: la position de objet dans la liste, ou None si objet vaut None"""
    if objet is None:
        return None
    for i, x in enumerate(liste):
        if x is objet:
            return i
    raise ValueError("objet absent de la liste")


def _element(liste, indice):
    """:return: liste[indice], ou None si indice vaut None"""
    return None if indice is None else liste[indice]


def _texte(moment):
    """:return: la date ou le datetime au format ISO (str), ou None"""
    return None if moment is None else moment.isoformat()


def _datetime(texte):
    """:return: le datetime écrit au format ISO, ou None"""
    return None if texte is None else datetime.fromisoformat(texte)


def _date(texte):
    """:return: la date écrite au format ISO (date, ou datetime si l'heure est présente), ou None"""
    if texte is None:
        return None
    if "T" in texte:
        return datetime.fromisoformat(texte)
    return date.fromisoformat(texte)
