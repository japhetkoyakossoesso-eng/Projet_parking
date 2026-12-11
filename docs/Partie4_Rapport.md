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
| vue/ | vue_graphique.py : classe VueGraphique (la fenêtre, menu latéral et 5 pages). Pour qu'il reste lisible, le reste est à part : theme.py (couleurs, police, thème ttk), dessins.py (plan du parking et graphiques), borne.py (BorneDialogue, l'écran de la borne pour un non abonné) |
| controleur/ | Méthodes pour la fenêtre : plan(), seDesabonner(), historiqueClient(), nbPassagesPeriode(), estRegulier(), modifierClient(), supprimerClient(). editerStatistiques() est retirée (voir section 5) |
| main.py | Lance l'interface graphique par défaut, le menu console avec --console. Si Tkinter ou l'écran manque, on passe au menu console. Deux nouveaux choix : 14 Modifier un client, 15 Supprimer un client |
| tests/ | test_vue_graphique.py (24 tests), deux nouvelles classes de tests dans test_controleur.py (18 tests) et le choix du format dans test_edition.py |
| docs/ | Captures d'écran des pages et de la borne (captures/), diagramme de classes des Parties 3 et 4 (diagramme_partie4.png) |

La vue ne contient aucune règle métier. Elle lit ce que l'utilisateur saisit, appelle le contrôleur, puis affiche ce qu'il renvoie. Par exemple, pour savoir si une voiture peut entrer, la fenêtre appelle `ctrl.raisonRefus(client)` : elle ne regarde jamais elle-même les places du parking.

## 3. Utilisation

```
python3 main.py
```

### L'apparence

On voulait une fenêtre qui ressemble à une application actuelle, sans rien installer. On a donc gardé Tkinter et recoloré le thème ttk « clam » (le seul thème intégré qui accepte les couleurs sur Mac, Windows et Linux) :

- à gauche, un menu sombre avec le logo et une entrée par page ; la page active est en violet et les entrées s'éclairent au passage de la souris ;
- en haut, le titre de la page et une carte « Client sélectionné » avec une pastille de couleur selon le statut (gris : non abonné, violet : abonné, doré : super abonné). Toutes les actions portent sur ce client ;
- le contenu est rangé dans des cartes blanches sur un fond gris clair ;
- les chiffres clés (places libres, taux d'occupation, passages, voitures chez le partenaire) sont dans de petites cartes avec une barre de couleur ;
- en bas, le journal façon terminal : vert pour ce qui a réussi, rouge pour ce qui a été refusé.

Les dessins (plan, voitures, graphiques) sont faits sur des `Canvas`, avec des rectangles aux coins arrondis obtenus par un polygone lissé (`smooth=True`).

### Les pages

| Page | Ce qu'on y fait |
|---|---|
| Parking | Les chiffres clés, les deux panneaux lumineux des accès, et le plan : une rangée par niveau avec son allée, une case par place avec ses dimensions. Une place libre est verte ; une place occupée est rouge, avec une petite voiture dessinée et sa plaque. En dessous, les voitures du parking partenaire |
| Clients | Formulaire de création d'un client, choix de la formule, boutons S'abonner et Se désabonner. Sous le tableau, Modifier le client (nom et adresse) et Supprimer le client (avec confirmation). Le tableau des clients donne leur statut, où est leur voiture et leurs services en attente ; un client régulier non abonné est écrit en orange. Le second tableau donne tous les passages de la voiture du client sélectionné |
| Entrée / sortie | Se garer : on choisit l'accès avec deux gros boutons, puis la borne s'ouvre ; le ticket délivré s'affiche comme un vrai ticket jaune. Reprendre ma voiture : choix de l'accès et ticket, prérempli avec le dernier ticket délivré |
| Services | Maintenance, entretien ou livraison (date, heure, adresse). Les champs de livraison ne s'activent que si on choisit la livraison. Liste des services en attente et bouton pour les réaliser |
| Statistiques | Les chiffres clés, le nombre de passages entre deux dates, un graphique en barres des passages par jour, un autre des services demandés, le rapport complet de la Partie 3 et les trois boutons d'édition (texte, HTML, SVG) |

La borne est une petite fenêtre séparée : bandeau sombre avec le numéro de l'accès, textes fournis par le contrôleur, mode de paiement et abonnement proposé.

Les boutons Sauvegarder et Charger sont en bas du menu de gauche. Le menu Fichier propose aussi Sauvegarder (Ctrl+S, ou Cmd+S sur Mac, fichier daté dans `sauvegardes/`), Sauvegarder sous..., Charger une sauvegarde (Ctrl+O ou Cmd+O, avec une confirmation car le parking en cours est remplacé) et Quitter.

![Page Parking](captures/parking.png){width=100%}

![Page Clients](captures/clients.png){width=100%}

![Page Entrée / sortie](captures/entree_sortie.png){width=100%}

![La borne à tickets](captures/borne.png){width=100%}

![Page Services](captures/services.png){width=100%}

![Page Statistiques](captures/statistiques.png){width=100%}

Les erreurs de saisie (champ vide, hauteur qui n'est pas un nombre, date invalide) sont signalées par une petite fenêtre ou en rouge, et le programme continue.

## 4. Les tests

```
python3 -m unittest discover -s tests -v
```

Résultat : 272 tests, OK. Les 24 tests de l'interface sont ignorés sur une machine sans Tkinter ou sans écran (ils sont marqués `skipUnless`).

Pour tester la fenêtre sans cliquer, on remplit les champs par programme, on appelle la méthode du bouton (`vue.seGarer()`, `vue.sortir()`…) et on regarde ce qui est affiché. Les fenêtres qui attendent l'utilisateur (borne, choix de fichier, confirmation) sont remplacées par des `mock`.

| Fichier | Ce qui est vérifié |
|---|---|
| test_vue_graphique.py | Navigation entre les pages, chiffres clés après une entrée, création d'un client (il devient le client sélectionné), hauteur invalide, entrée puis sortie avec le ticket et panneau mis à jour, borne annulée, abonnement et service, voiture au parking partenaire, sauvegarde puis chargement, trace de passage du client sélectionné (et changement de client), client régulier en orange, passages entre deux dates (cas normal, date invalide, dates inversées), modification d'une livraison, réalisation d'une maintenance, désabonnement, action sans client sélectionné, édition HTML, modifier un client (et annuler), supprimer un client (et refus si sa voiture est garée) |
| test_edition.py | La fonction editer() : les trois formats, format inconnu (ValueError), édition à partir des statistiques du contrôleur. Les deux premiers tests étaient avant dans test_controleur.py |
| test_controleur.py | historiqueClient (jamais venu, passage terminé, voiture encore garée, parking partenaire, pas de mélange entre clients), nbPassagesPeriode (aujourd'hui, période sans passage, dates inversées), estRegulier (seuil atteint, abonné exclu), modifierClient (cas normal, nom vide), supprimerClient (cas normal, voiture garée, services en attente, abonnement terminé, statistiques et sauvegarde conservées) |

Les tests des parties précédentes passent toujours.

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
| ControleurParking.modifierClient(client, nom, adresse) | Corriger une faute de frappe ou un déménagement. La voiture ne change pas : son immatriculation sert de trace de passage |
| ControleurParking.supprimerClient(client) | Refusé si la voiture est encore prise en charge ou s'il reste des services en attente. Les anciens passages restent dans l'historique, donc dans les statistiques et la sauvegarde |

Le diagramme ci-dessous reprend les classes utilisées en Parties 3 et 4 (seules les méthodes utiles à la lecture sont indiquées). En bleu, ce qui a été ajouté en Partie 3 ; en vert, en Partie 4.

![Diagramme de classes des Parties 3 et 4](diagramme_partie4.png){width=100%}

### Correction du MVC pour les éditions

En Partie 3, ControleurParking.editerStatistiques(format, chemin) importait les classes Edition depuis vue/ et écrivait le fichier. Le contrôleur dépendait donc de la vue, ce qui va contre le MVC. On a corrigé :

- le contrôleur ne fait plus que préparer les chiffres avec statistiques() ;
- c'est la vue qui choisit le format, avec la fonction editer(format, stats, chemin) de vue/edition.py (un dictionnaire EDITIONS relie chaque format à sa classe) ;
- la console et la fenêtre appellent ctrl.statistiques() puis editer(...).

Les dépendances vont maintenant toutes dans le même sens : vue → contrôleur → modèle. Aucun fichier de controleur/, modele/ ou persistance/ n'importe vue/.

Aucune classe du modèle n'a changé : tout ce dont la fenêtre avait besoin existait déjà, il fallait seulement le rendre accessible par le contrôleur. Les messages renvoyés par le contrôleur sont les mêmes pour la console et pour la fenêtre.

## 6. Répartition du travail

On a continué d'alterner les rôles (P1 : Japhet modèle, P2 : Mohamed modèle, P3 : Japhet modèle).

| Membre | Travail |
|---|---|
| Ayachi Mohamed Ramzi | Interface graphique (vue_graphique.py, theme.py, dessins.py, borne.py : pages, thème, plan et graphiques), méthodes ajoutées au contrôleur, main.py |
| Japhet KOYAKOSSO ESSO | Tests de l'interface et du contrôleur, captures d'écran, diagramme de classes, rapport |
| Les deux | Choix des pages et des couleurs, vérification que toutes les fonctionnalités sont dans la fenêtre, exécution de tous les tests |

## 7. Bilan

Le projet est complet : les use cases « Se garer », « Reprendre la voiture », les services, le pack garantie, les statistiques et la persistance sont accessibles depuis la console et depuis la fenêtre. Le découpage MVC nous a bien servi : le modèle n'a pas bougé pendant cette partie, et les tests des parties précédentes ont continué de passer sans modification.
