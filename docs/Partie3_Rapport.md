# Projet DreamPark : Partie 3

## Gestion des statistiques

**Équipe :** 404 Places Not Found  
**Membres :** Japhet KOYAKOSSO ESSO, Ayachi Mohamed Ramzi  
**Formation :** L3 MIASHS, parcours Informatique et SHS  
**Université Toulouse 2 Jean-Jaurès**

---

## 1. Ce que fait cette partie

Cette partie réalise les use cases « Consulter les statistiques » et « Éditer les statistiques » de l'administrateur.

Le système garde une trace de chaque passage : un placement terminé n'est jamais supprimé, il reste dans la liste des placements de sa place. Les voitures des super-abonnés envoyées au parking partenaire ont aussi leur trace (classe StationnementPartenaire). À partir de ces traces, on calcule :

- le nombre de passages, en tout ou sur une période ;
- le nombre de passages par jour ;
- la durée moyenne de stationnement ;
- le taux d'occupation du parking en ce moment ;
- la trace de passage de chaque voiture, à DreamPark et au parking partenaire ;
- les clients réguliers non abonnés, à qui on peut proposer un abonnement ;
- l'activité par service : maintenances, entretiens et livraisons demandés et réalisés.

L'administrateur peut afficher ces chiffres, ou les éditer dans trois types de documents : un fichier texte, une page HTML et une image du plan du parking (SVG). Chaque format est une classe : ajouter un format (CSV, PDF…) revient à écrire une sous-classe, sans toucher au reste.

Pour que les statistiques ne soient pas perdues à chaque arrêt du programme, l'état complet du parking (historique compris) peut être sauvegardé dans un fichier JSON puis rechargé.

## 2. Ce qui a été fait

| Dossier | Contenu |
|---|---|
| modele/ | Méthodes de statistiques dans Parking ; attribut Placement.parService |
| vue/ | edition.py : Edition et ses 3 sous-classes (texte, HTML, image) ; 2 choix de menu ; onglet Statistiques de l'interface graphique |
| controleur/ | statistiques(), editerStatistiques(format, chemin), sauvegarder(), charger() |
| persistance/ | sauvegarde_json.py : sauvegarde et chargement de tout l'état du parking |
| tests/ | test_statistiques.py, test_edition.py, tests du contrôleur, test_persistance.py |

## 3. Utilisation

Menu console (`python3 main.py --console`) :

```
10. Consulter les statistiques
11. Éditer les statistiques
12. Sauvegarder le parking
13. Charger une sauvegarde
```

Le choix 11 demande le format (texte, page web ou plan du parking) puis le nom du fichier, sans l'extension. Si le fichier ne peut pas être écrit, un message s'affiche au lieu d'arrêter le programme. Dans l'interface graphique (`python3 main.py`), l'onglet Statistiques affiche les mêmes chiffres et propose les trois éditions.

Exemple de fichier texte :

```
DreamPark : statistiques
Édité le 02/12/2026 à 17:11

Passages à DreamPark : 1
Voitures garées au parking partenaire (pack garantie) : 0
Durée moyenne de stationnement : aucun passage terminé
Taux d'occupation actuel : 10 %

Passages par jour :
  02/12/2026 : 1

Activité par service (demandés / réalisés) :
  Maintenance : 0 / 0
  Entretien : 0 / 0
  Livraison : 0 / 0

Trace de passage par voiture (DreamPark / partenaire) :
  AB-123-CD : 1 / 0

Clients réguliers (au moins 3 passages) à qui proposer un abonnement :
  aucun
```

La page HTML reprend ces chiffres dans des tableaux. Sur le plan SVG, chaque niveau est une ligne et chaque place un rectangle à son nom : vert si elle est libre, rouge si elle est occupée.

Un client est régulier à partir de 3 passages (constante SEUIL_REGULIER du contrôleur).

## 4. Les tests

```
python3 -m unittest discover -s tests -v
```

Résultat : 236 tests, OK. Les 7 tests de l'interface graphique sont ignorés sur une machine sans Tkinter ou sans écran.

| Fichier | Ce qui est vérifié |
|---|---|
| test_statistiques.py | Passages (parking vide, en cours et terminés, entre deux dates avec bornes incluses, maintenance non comptée), passages par jour, durée moyenne (aucun passage terminé, deux passages, passage en cours ignoré, visite coupée par une maintenance), taux d'occupation (vide, plein, partiel, parking sans place), historique et trace par voiture (ordre, voiture inconnue, parking partenaire), clients réguliers (seuil atteint, sous le seuil, abonnés exclus, seuil invalide), activité par service |
| test_edition.py | Fichier créé pour chaque format, durée lisible, HTML avec tableau et noms échappés, SVG avec un rectangle par place en vert ou en rouge, dossier inexistant |
| test_controleur.py | Clés des statistiques, scénario entrée puis sortie, client régulier, statistiques identiques après sauvegarde et chargement, trois éditions, format inconnu |
| test_persistance.py | Sauvegarde et chargement de tout l'état, y compris l'historique |

Pour tester des durées précises, on crée le placement normalement puis on modifie dateDebut et dateFin à la main : sinon toutes les dates valent « maintenant ».

## 5. Modifications par rapport aux artefacts de modélisation

| Ajout | Pourquoi |
|---|---|
| Placement.parService | Une maintenance ou un entretien sort la voiture puis la regare, ce qui crée un nouveau placement. Sans cet attribut, chaque service comptait comme une nouvelle visite du client et faussait les statistiques |
| Parking.visites() | Regroupe un placement et les placements parService qui le suivent en une seule visite. Les autres calculs s'appuient dessus |
| Parking.nbPassages(debut, fin) | Fréquentation sur toute la vie du parking ou sur une période |
| Parking.passagesParJour() | Jours les plus chargés, utile pour de futurs réaménagements |
| Parking.dureeMoyenneStationnement() | Ne compte que les visites terminées. None s'il n'y en a aucune |
| Parking.tauxOccupation() | Indicateur de remplissage entre 0 et 1 |
| Parking.historiqueVoiture(immat), passagesParVoiture() | La trace de passage de chaque voiture demandée par le sujet, parking partenaire compris |
| Parking.clientsReguliers(clients, seuil) | Proposer un abonnement aux clients les plus réguliers, donc seulement aux non abonnés |
| Parking.activiteParService(clients), servicesEffectues(clients) | L'activité du parking selon les différents services |
| Client.nbFrequentations | Ne compte plus les placements parService |
| Edition et ses sous-classes (vue) | L'édition sous plusieurs formats relève de la vue. Une sous-classe par format, qui redéfinit seulement contenu(stats) |
| ControleurParking.statistiques(), editerStatistiques() | La vue ne lit pas le modèle : elle reçoit un dictionnaire préparé par le contrôleur |
| SauvegardeJSON | Garder l'historique d'une exécution à l'autre |

On n'a pas ajouté de classe Statistiques dans le modèle, comme annoncé en Partie 0 : les placements conservés sont déjà la trace de passage, et les calculs portent sur tout le parking, donc ils vont dans Parking. Le parking ne connaît pas la liste des clients (c'est le contrôleur qui la tient) : clientsReguliers, activiteParService et servicesEffectues la reçoivent en paramètre.

Comme dans les parties précédentes, un cas normal (aucun passage, voiture inconnue) renvoie 0, None ou une liste vide, et seule une erreur de programmation (seuil inférieur à 1, format inconnu) lève une exception.

## 6. Répartition du travail

| Membre | Travail |
|---|---|
| Japhet KOYAKOSSO ESSO | Méthodes de statistiques du modèle, éditions, contrôleur, menu, rapport |
| Ayachi Mohamed Ramzi | Tests des statistiques et des éditions (test_statistiques.py, test_edition.py), écrits à deux avec Japhet |
| Les deux | Choix des noms des méthodes, persistance, mise en commun et exécution de tous les tests |

## 7. Suite

La Partie 4 est l'interface graphique (Tkinter). Elle réutilise directement statistiques() et editerStatistiques() du contrôleur, ainsi que la sauvegarde.
