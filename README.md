# Projet_parking : DreamPark

Système de gestion du parking automatisé DreamPark, réalisé en Python dans le cadre de la L3 MIASHS (parcours Informatique et SHS) à l'Université Toulouse 2 Jean-Jaurès.

Équipe 404 Places Not Found : Japhet KOYAKOSSO ESSO, Ayachi Mohamed.

---

## 1. Ce qu'il faut installer

### Obligatoire

| Outil | Version | Pourquoi |
|---|---|---|
| Python | 3.10 ou plus | Le langage du projet |
| Git | toute version récente | Récupérer le dépôt et changer de branche |

Le projet n'utilise que la bibliothèque standard de Python, donc il n'y a aucun paquet à installer avec `pip` pour le faire tourner. Les modules utilisés sont déjà fournis avec Python :

| Module | Utilisation dans le projet |
|---|---|
| `unittest` | Les tests unitaires (dossier `tests/`) |
| `pydoc` | La génération de la documentation à partir des docstrings |
| `datetime` | Les dates des placements, contrats et services |
| `json` | La persistance : sauvegarde de l'état du parking dans un fichier |
| `tkinter` | L'interface graphique (Partie 4) |

### Installer Python et Git

Windows :
1. Télécharger Python sur https://www.python.org/downloads/ et cocher « Add Python to PATH » pendant l'installation. Tkinter est inclus.
2. Télécharger Git sur https://git-scm.com/download/win.

macOS :
```bash
brew install python git
```
Si `brew` n'est pas installé, Python est aussi disponible sur https://www.python.org/downloads/. Tkinter est inclus.

Linux (Ubuntu, Debian) :
```bash
sudo apt update
sudo apt install python3 python3-venv python3-tk git
```
Sous Linux, `python3-tk` est nécessaire pour l'interface graphique, car tkinter n'est pas toujours installé avec Python.

Pour vérifier que tout est en place :
```bash
python3 --version
git --version
python3 -c "import tkinter; print('tkinter OK')"
```
Sous Windows, remplacez `python3` par `python` dans toutes les commandes de ce fichier.

### Facultatif mais pratique

| Outil | Installation | À quoi il sert |
|---|---|---|
| Un éditeur : VS Code (avec l'extension Python) ou PyCharm Community | Sites officiels | Écrire le code, lancer les tests en un clic |
| `coverage` | `pip install coverage` | Mesurer quelle part du code les tests exécutent |
| `pylint` ou `flake8` | `pip install pylint` | Relire le code automatiquement (nommage, style, erreurs fréquentes) |

Ces outils ne sont pas nécessaires pour lancer le projet.

---

## 2. Récupérer le projet

Le dépôt est hébergé sur le GitLab de l'université (https://mi-git.univ-tlse2.fr/).

```bash
git clone <adresse-du-depot> Projet_parking
cd Projet_parking
```

Tout le travail est sur la branche `main`. Chaque partie est aussi rendue sous forme de zip (`KOYAKOSSOESSO_AYACHI_PartieXX.zip`) :

| Partie | Contenu |
|---|---|
| 0 | Spécification fonctionnelle et spécification des tests |
| 1 | Use case « Se garer » |
| 2 | Use case « Reprendre la voiture » |
| 3 | Gestion des statistiques et persistance |
| 4 | Interface graphique |

---

## 3. Environnement virtuel (conseillé)

Un environnement virtuel isole les outils facultatifs (`coverage`, `pylint`) du reste de votre ordinateur.

```bash
python3 -m venv .venv
```

Pour l'activer :
- Linux ou macOS : `source .venv/bin/activate`
- Windows : `.venv\Scripts\activate`

Puis, si vous voulez les outils facultatifs :
```bash
pip install coverage pylint
```

Pour le désactiver : `deactivate`. Le dossier `.venv/` ne doit pas être envoyé sur git (il est dans le `.gitignore`).

---

## 4. Lancer le projet

Depuis le dossier `Projet_parking` :

```bash
python3 main.py            # interface graphique (Tkinter)
python3 main.py --console  # menu console
```

Si Tkinter n'est pas installé (ou s'il n'y a pas d'écran), `python3 main.py` le signale et ouvre le menu console à la place.

### Interface graphique

La fenêtre a un menu sombre à gauche pour passer d'une page à l'autre, le client sélectionné en haut (toutes les actions portent sur ce client) et un journal en bas qui affiche les messages (en vert ce qui a réussi, en rouge ce qui a été refusé). Elle n'utilise que Tkinter, avec le thème ttk « clam » recoloré. Des captures sont dans `docs/captures/`.

| Page | Ce qu'on y fait |
|---|---|
| Parking | Les chiffres clés, les panneaux des accès 1 et 2 (places disponibles) et le plan des places : vert si libre, rouge si occupée, avec l'immatriculation de la voiture garée. En dessous, les voitures garées au parking partenaire |
| Clients | Créer un client et sa voiture, le modifier ou le supprimer, voir tous les clients (statut, où est la voiture, services en attente), s'abonner (Mensuel ou Pack garantie) et se désabonner. Les clients réguliers non abonnés sont en orange (on peut leur proposer un abonnement). En dessous, la trace de passage de la voiture du client sélectionné |
| Entrée / sortie | Se garer par l'accès 1 ou 2 : la borne demande le mode de paiement et propose un abonnement, puis délivre le ticket. Reprendre sa voiture avec son ticket (sans ticket pour un super-abonné ou une voiture garée chez le partenaire) |
| Services | Demander une maintenance, un entretien ou une livraison (date, heure, adresse), modifier la livraison en attente, réaliser les services en attente |
| Statistiques | Consulter les statistiques (chiffres clés et graphiques), compter les passages entre deux dates, et les éditer en texte, en page HTML ou en plan SVG |

Les boutons en bas du menu de gauche et le menu Fichier sauvegardent le parking (Ctrl+S, Cmd+S sur Mac, fichier daté dans `sauvegardes/`), « Sauvegarder sous... » et chargent une sauvegarde (Ctrl+O).

### Menu console

Le menu console propose les mêmes fonctionnalités : créer, modifier ou supprimer un client, se garer, s'abonner, reprendre sa voiture, demander, modifier et réaliser des services, voir l'état du parking et les clients, consulter et éditer les statistiques, sauvegarder et charger le parking.

Pack garantie : quand DreamPark n'a pas de place pour la voiture d'un super-abonné, elle est garée dans le parking partenaire (classe `ParkingPartenaire`). Il est simulé comme un parking sans limite de places : il ne gère ni les places ni leur numéro, il accepte toujours la voiture et garde la trace des passages.

Le parking de démonstration a 2 niveaux (A et B) de 5 places de tailles différentes. Les places A5 et B5 sont les seules assez grandes pour une voiture de 2.40 m x 5.90 m : c'est pratique pour tester le parking plein et le parking partenaire.

### Sauvegarder et recharger le parking

Le choix 12 du menu console (ou Fichier > Sauvegarder dans la fenêtre) enregistre tout l'état du parking (places, clients, voitures, abonnements, services et historique des passages) dans un fichier JSON. Par défaut, le fichier est daté et rangé dans `sauvegardes/` (par exemple `sauvegardes/dreampark_20261201_143700.json`), ce qui permet de garder des archives. Le choix 13 (ou Fichier > Charger) recharge une sauvegarde : le parking en cours est remplacé par une nouvelle instance recréée à partir du fichier.

Le fichier JSON se lit avec n'importe quel éditeur, ce qui est pratique pour la maintenance. Le dossier `sauvegardes/` est dans le `.gitignore`.

---

## 5. Lancer les tests

Tous les tests :
```bash
python3 -m unittest discover tests -v
```

Un seul fichier de tests :
```bash
python3 -m unittest tests.test_parking -v
```

Un seul test :
```bash
python3 -m unittest tests.test_parking.TestParking.test_parking_est_un_singleton
```

Mesurer la couverture des tests (si `coverage` est installé) :
```bash
coverage run -m unittest discover tests
coverage report -m
```

Les tests de l'interface graphique (`test_vue_graphique.py`) sont ignorés si Tkinter n'est pas installé ou s'il n'y a pas d'écran.

Pensez à relancer tous les tests avant chaque commit, pour vérifier qu'une modification n'a rien cassé.

---

## 6. Générer la documentation

La documentation est générée à partir des docstrings avec pydoc, sans rien installer.

Afficher la documentation d'un module dans le terminal :
```bash
python3 -m pydoc modele.parking
```

Créer une page HTML (le fichier `modele.parking.html` apparaît dans le dossier courant) :
```bash
python3 -m pydoc -w modele.parking
```

Parcourir toute la documentation dans le navigateur :
```bash
python3 -m pydoc -b
```

---

## 7. Organisation du dépôt

```
Projet_parking/
├── main.py                # point d'entrée de l'application
├── README.md
├── docs/
│   ├── Partie0_Specification.md
│   └── Partie1_Rapport.md ... Partie4_Rapport.md
├── modele/                # classes métier
│   ├── __init__.py
│   ├── parking.py         # Parking, Place, Placement, ParkingPartenaire
│   ├── client.py          # Client, Voiture, Abonnement, Contrat
│   ├── services.py        # Service, Maintenance, Entretien, Livraison, Voiturier
│   ├── acces.py           # Acces, Camera, BorneTicket, PanneauAffichage, Teleporteur
│   └── exceptions.py      # PlaceOccupeeError, PlaceIncompatibleError...
├── vue/                   # affichage console puis interface tkinter
│   ├── __init__.py
│   ├── vue_console.py     # VueConsole : menus et saisies au clavier
│   ├── vue_graphique.py   # VueGraphique : la fenêtre Tkinter et ses 5 pages
│   ├── theme.py           # couleurs, police et thème ttk de la fenêtre
│   ├── dessins.py         # plan du parking et graphiques (Canvas)
│   ├── borne.py           # BorneDialogue : la fenêtre de la borne à tickets
│   └── edition.py         # éditions des statistiques : texte, HTML, image SVG
├── controleur/            # lien entre la vue et le modèle
│   ├── __init__.py
│   └── controleur_parking.py  # ControleurParking : parking de démonstration, actions du menu
├── persistance/           # sauvegarde et chargement des données
│   ├── __init__.py
│   └── sauvegarde_json.py # SauvegardeJSON : état complet du parking <-> fichier JSON
└── tests/                 # tests unittest
    ├── __init__.py
    ├── test_parking.py            # TestParking
    ├── test_place.py              # TestPlace
    ├── test_placement.py          # TestPlacement
    ├── test_voiture.py            # TestVoiture
    ├── test_camera.py             # TestCamera
    ├── test_borne_ticket.py       # TestBorneTicket
    ├── test_panneau_affichage.py  # TestPanneauAffichage
    ├── test_teleporteur.py        # TestTeleporteur
    ├── test_acces.py              # TestAcces (intégration, avec Mock)
    ├── test_controleur.py         # le contrôleur de bout en bout
    ├── test_parking_partenaire.py # TestParkingPartenaire (pack garantie, sans limite)
    ├── test_persistance.py        # sauvegarde puis chargement : on retrouve le même parking
    ├── test_vue_graphique.py      # interface graphique (ignorés sans Tkinter ni écran)
    ├── test_client.py             # TestClient, TestAbonnement, TestContrat
    ├── test_services.py           # maintenance, entretien, livraison
    ├── test_sortie.py             # « Reprendre la voiture »
    ├── test_statistiques.py       # statistiques du parking
    └── test_edition.py            # éditions texte, HTML, SVG
```

Les fichiers `__init__.py` ne contiennent qu'une docstring. Ils permettent d'importer les classes d'un dossier à l'autre, par exemple `from modele.parking import Parking` dans les tests.

L'application suit le patron MVC : le modèle ne connaît ni la vue ni le contrôleur, ce qui permet de le tester seul.

---

## 8. Problèmes fréquents

| Problème | Solution |
|---|---|
| `python3` n'est pas reconnu sous Windows | Utiliser `python`, ou réinstaller Python en cochant « Add Python to PATH » |
| `ModuleNotFoundError: No module named 'modele'` | Lancer la commande depuis le dossier `Projet_parking`, et vérifier que chaque dossier contient un fichier `__init__.py` |
| `No module named 'tkinter'` sous Linux | `sudo apt install python3-tk` |
| `pip` refuse d'installer (« externally managed environment ») | Créer et activer l'environnement virtuel de la section 3, puis relancer `pip install` |
