# Projet DreamPark : Partie 4

## Interface graphique

**Équipe :** 404 Places Not Found  
**Membres :** Japhet KOYAKOSSO ESSO, Ayachi Mohamed Ramzi  
**Formation :** L3 MIASHS, parcours Informatique et SHS  
**Université Toulouse 2 Jean-Jaurès**

---

## 1. Ce que fait cette partie

Cette partie remplace le menu console par une vraie fenêtre, faite avec Tkinter (bibliothèque fournie avec Python, rien à installer). L'interface couvre toutes les fonctionnalités du projet :

- créer un client et sa voiture ;
- s'abonner (Mensuel ou Pack garantie) et se désabonner ;
- se garer par l'un des deux accès : la borne demande le mode de paiement, propose un abonnement, puis délivre le ticket ;
- reprendre sa voiture avec son ticket (sans ticket pour un super-abonné ou une voiture garée chez le partenaire) ;
- voir les deux panneaux d'affichage et le plan des places, mis à jour après chaque entrée ou sortie ;
- voir les voitures garées au parking partenaire (pack garantie) ;
- demander une maintenance, un entretien ou une livraison, modifier la livraison en attente, réaliser les services ;
- voir la trace de passage de la voiture d'un client ;
- repérer les clients réguliers non abonnés, à qui proposer un abonnement ;
- consulter les statistiques, compter les passages entre deux dates, et les éditer en texte, en HTML ou en plan SVG ;
- sauvegarder le parking dans un fichier JSON et recharger une sauvegarde.

Le menu console reste disponible (`python3 main.py --console`). Les deux interfaces passent par le même contrôleur : c'est l'intérêt du MVC, on a ajouté une vue sans toucher au modèle.

## 2. Ce qui a été fait

| Dossier | Contenu |
|---|---|
| vue/ | vue_graphique.py : classe VueGraphique (la fenêtre, 5 onglets) et BorneDialogue (la fenêtre de la borne pour un non abonné) |
| controleur/ | Méthodes pour la fenêtre : plan(), seDesabonner(), historiqueClient(), nbPassagesPeriode(), estRegulier() |
| main.py | Lance l'interface graphique par défaut, le menu console avec --console. Si Tkinter ou l'écran manque, on passe au menu console |
| tests/ | test_vue_graphique.py (18 tests) et une nouvelle classe de tests dans test_controleur.py (10 tests) |
| docs/captures/ | Captures d'écran des onglets |

La vue ne contient aucune règle métier. Elle lit ce que l'utilisateur saisit, appelle le contrôleur, puis affiche ce qu'il renvoie. Par exemple, pour savoir si une voiture peut entrer, la fenêtre appelle `ctrl.raisonRefus(client)` : elle ne regarde jamais elle-même les places du parking.

## 3. Utilisation

```
python3 main.py
```

En haut, le bandeau « Client sélectionné » : toutes les actions portent sur ce client. En bas, le journal affiche les messages du contrôleur, en vert ce qui a réussi et en rouge ce qui a été refusé.

| Onglet | Ce qu'on y fait |
|---|---|
| Parking | Les panneaux des accès 1 et 2 et le plan : une ligne par niveau, une case par place, verte si libre, rouge si occupée, avec ses dimensions et l'immatriculation de la voiture garée. En dessous, les voitures du parking partenaire |
| Clients et abonnements | Formulaire de création d'un client, choix de la formule, boutons S'abonner et Se désabonner. Le tableau des clients donne leur statut, où est leur voiture et leurs services en attente ; un client régulier non abonné est écrit en orange. Le second tableau donne tous les passages de la voiture du client sélectionné |
| Entrée / sortie | Se garer (choix de l'accès, puis fenêtre de la borne) et Reprendre ma voiture (choix de l'accès et ticket, prérempli avec le dernier ticket délivré) |
| Services | Maintenance, entretien ou livraison (date, heure, adresse). Les champs de livraison ne s'activent que si on choisit la livraison. Liste des services en attente et bouton pour les réaliser |
| Statistiques | Les chiffres de la Partie 3, le nombre de passages entre deux dates, et les trois boutons d'édition |

Le menu Fichier propose Sauvegarder (Ctrl+S, fichier daté dans `sauvegardes/`), Sauvegarder sous..., Charger une sauvegarde (Ctrl+O, avec une confirmation car le parking en cours est remplacé) et Quitter.

![Onglet Parking](captures/parking.png)

![Onglet Clients et abonnements](captures/clients.png)

![Onglet Entrée / sortie](captures/entree_sortie.png)

![Onglet Services](captures/services.png)

![Onglet Statistiques](captures/statistiques.png)

Les erreurs de saisie (champ vide, hauteur qui n'est pas un nombre, date invalide) sont signalées par une petite fenêtre ou en rouge, et le programme continue.

## 4. Les tests

```
python3 -m unittest discover -s tests -v
```

Résultat : 257 tests, OK. Les 18 tests de l'interface sont ignorés sur une machine sans Tkinter ou sans écran (ils sont marqués `skipUnless`).

Pour tester la fenêtre sans cliquer, on remplit les champs par programme, on appelle la méthode du bouton (`vue.seGarer()`, `vue.sortir()`…) et on regarde ce qui est affiché. Les fenêtres qui attendent l'utilisateur (borne, choix de fichier, confirmation) sont remplacées par des `mock`.

| Fichier | Ce qui est vérifié |
|---|---|
| test_vue_graphique.py | Création d'un client (il devient le client sélectionné), hauteur invalide, entrée puis sortie avec le ticket et panneau mis à jour, borne annulée, abonnement et service, voiture au parking partenaire, sauvegarde puis chargement, trace de passage du client sélectionné (et changement de client), client régulier en orange, passages entre deux dates (cas normal, date invalide, dates inversées), modification d'une livraison, réalisation d'une maintenance, désabonnement, action sans client sélectionné, édition HTML |
| test_controleur.py | historiqueClient (jamais venu, passage terminé, voiture encore garée, parking partenaire, pas de mélange entre clients), nbPassagesPeriode (aujourd'hui, période sans passage, dates inversées), estRegulier (seuil atteint, abonné exclu) |

Les 229 tests des parties précédentes passent toujours.

## 5. Modifications par rapport aux artefacts de modélisation

| Ajout | Pourquoi |
|---|---|
| VueGraphique (vue) | La fenêtre principale. Elle ne connaît que le contrôleur |
| BorneDialogue (vue) | Les questions de la borne (paiement, abonnement) dans une petite fenêtre, comme dans le diagramme d'activité « Se garer » |
| ControleurParking.plan() | Donne pour chaque place son niveau, ses dimensions, son état et la voiture garée, pour dessiner le plan |
| ControleurParking.seDesabonner(client) | Le désabonnement manquait dans le menu console |
| ControleurParking.historiqueClient(client) | La trace de passage d'une voiture, à DreamPark et au parking partenaire, pour l'afficher sous le tableau des clients |
| ControleurParking.nbPassagesPeriode(debut, fin) | Utilise Parking.nbPassages(debut, fin) de la Partie 3, qui n'était pas accessible depuis la vue. Lève ValueError si les dates sont inversées |
| ControleurParking.estRegulier(client) | Pour mettre en évidence les clients à qui proposer un abonnement |

Aucune classe du modèle n'a changé : tout ce dont la fenêtre avait besoin existait déjà, il fallait seulement le rendre accessible par le contrôleur. Les messages renvoyés par le contrôleur sont les mêmes pour la console et pour la fenêtre.

## 6. Répartition du travail

On a continué d'alterner les rôles (P1 : Japhet modèle, P2 : Mohamed modèle, P3 : Japhet modèle).

| Membre | Travail |
|---|---|
| Ayachi Mohamed Ramzi | Interface graphique (vue_graphique.py), méthodes ajoutées au contrôleur, main.py |
| Japhet KOYAKOSSO ESSO | Tests de l'interface et du contrôleur, captures d'écran, rapport |
| Les deux | Choix des onglets, vérification que toutes les fonctionnalités sont dans la fenêtre, exécution de tous les tests |

## 7. Bilan

Le projet est complet : les use cases « Se garer », « Reprendre la voiture », les services, le pack garantie, les statistiques et la persistance sont accessibles depuis la console et depuis la fenêtre. Le découpage MVC nous a bien servi : le modèle n'a pas bougé pendant cette partie, et les tests des parties précédentes ont continué de passer sans modification.
