# À toi de jouer !

Sous Windows avec Python 3 et Tkinter, installe une fois les dépendances avec
`python -m pip install -r requirements.txt`. Le jeu fonctionne ensuite hors ligne.

Double-clique sur **Jouer.bat**. Dans **config.json**, règle `lettres` (par exemple
`["A", "B", "V"]`) et `plein_ecran` (true ou false). Espace répète la consigne,
F11 change le mode d’affichage et Échap ferme le jeu.

Le réglage `"filtre_clavier": true` limite les touches pendant que la fenêtre
du jeu est active. Les lettres, Échap, F11, Espace et le volume restent disponibles.
Le filtre intercepte notamment Windows, Menu, Alt, Ctrl, Tab et les chiffres.
Pour retrouver les raccourcis, clique hors du jeu ou quitte avec Échap.
Pour désactiver le filtre, mets la valeur à `false` puis relance le jeu.
Certains raccourcis système comme Ctrl + Alt + Suppr restent prioritaires.

Une bonne réponse interrompt immédiatement la consigne ou un retour négatif. Les autres
frappes pendant les consignes et les encouragements sont ignorées.

## Modes de jeu

| Lanceur | Commande | Règle |
| --- | --- | --- |
| Jouer.bat | `python jeu.py --mode cherche` | Cherche et trouve. Retrouve les lettres choisies dans config.json. |
| Clavier-magique.bat | `python jeu.py --mode libre` | Le clavier magique. Chaque touche de A à Z affiche et prononce la lettre avec son exemple. |
| Tour-a-tour.bat | `python jeu.py --mode alternance` | Tour à tour. Alterne les deux activités en commençant par Cherche et trouve. |

Marin annonce chaque activité à son début, quelle que soit la voix des lettres.
En jeu libre, une nouvelle lettre interrompt la précédente. Il n’y a ni cible ni correction.
Le fond reste uni jusqu’à la première frappe.

Dans config.json, `lettres_a_trouver` (10) fixe le nombre de réussites avant le jeu libre.
`minutes_libres` (2) règle sa durée. Par exemple, 0.5 donne 30 secondes.
Le cycle reprend automatiquement. Les annonces sont réglables dans Regler.bat.

## Choisir la voix

Double-clique sur **Choisir-voix.bat**, sélectionne **Voix originale** ou **Marin**
et clique sur **Enregistrer**. Relance **Jouer.bat** ou **Regler.bat**.
Le choix est local (voix-active.txt), sans appel à l’API. Par défaut, le jeu
utilise la voix originale. Chaque dossier conserve son propre plages.json.
L’éditeur reste attaché à la voix choisie à son ouverture.

Les prises manuelles et leurs versions traitées sont dans originale.
Les prises de Marin sont dans marin. Voir [VOIX.md](VOIX.md) pour la génération.

## Ajuster les sons

Double-clique sur **Regler.bat**. Chaque sélection lance la lecture.
Choisis une lettre ou une réaction dans la liste. Glisse les traits jaune et
rose sur l’enveloppe. Pour affiner, clique sur un trait puis utilise les flèches
gauche et droite (10 ms), ou Maj avec une flèche (un échantillon).
« Vue entière » montre toute la prise. « Centrer » agrandit la sélection.

Espace rejoue la sélection. Page ↑ et Page ↓ changent de son.
Les modifications sont enregistrées dès que tu relâches la souris ou utilises
une flèche. « Annuler les retouches » rétablit les bornes à l’arrivée sur ce son.
Ferme puis relance le jeu pour charger les modifications.

## Détection et format

`python detecter.py` analyse uniquement les fichiers du dossier originale, alphabet_processed.wav (A à Z dans l’ordre),
encouragements_processed.wav et negatif_processed.wav. Le détecteur mesure l’énergie par blocs de
10 ms, filtre les impulsions, regroupe les syllabes et garde une marge de silence.
Il crée plages.json si ce fichier est absent, sinon proposition.json.
`python detecter.py --remplacer` écrase uniquement les réglages de la voix originale.

Dans plages.json, chaque entrée de lettres, positifs ou negatifs indique une
origine relative au projet, un debut inclus et une fin exclue. Une unité
correspond à une trame (un échantillon par canal). À 48 000 Hz, 48 000 trames
durent une seconde. Seule la plage demandée est convertie en PCM 16 bits
en mémoire. Les enregistrements restent intacts. Les anciens fichiers Piper
et preparer.py ne sont plus utilisés par le jeu.