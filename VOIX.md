## Changer de voix hors ligne

Utilise **Choisir-voix.bat** puis relance le jeu ou l’éditeur. La commande
`Marin.bat --activer` sélectionne également Marin sans rien générer.
`Marin.bat --simulation` compte les prises manquantes sans contacter l’API.
`Marin.bat` sans argument lance la génération payante à partir de marin.json.
Les réglages des prises inchangées sont conservés.

## Créer une nouvelle prise avec GPT-Live

Le jeu reste hors ligne. Seule la génération utilise une clé OPENAI_API_KEY et
une session API facturée. Le script envoie la consigne, le texte et du silence.
Il ne lit ni microphone ni enregistrement personnel.

Dans PowerShell, depuis le dossier du jeu, prépare si nécessaire un environnement
séparé avec Python 3.11 ou supérieur (déjà installé sur ce poste).

```powershell
python -m venv .venv-voix
.\.venv-voix\Scripts\python.exe -m pip install "openai[realtime]==3.76.1"
```

```powershell
.\voix.bat B --mot bébé --simulation
.\voix.bat B --mot bébé --voix marin
```

La simulation affiche la consigne sans se connecter. Pour personnaliser la façon
de parler, ajoute par exemple `--style "En français, avec un grand sourire et une petite pause après la lettre."`.
Écoute le WAV qui s’ouvre et vérifie les mots, les pauses et la prononciation.
Seule la commande avec `--appliquer`, affichée à la fin, modifie le plages.json de la voix active.
Une copie de la configuration précédente reste dans prises. Relance le jeu
ou Regler.bat. Conserve les WAV sélectionnés avec plages.json.
Les voix de ces prises sont générées par intelligence artificielle.
## Comparer plusieurs voix

Double-clique sur **Audition.bat**. Modifie le texte et la consigne, coche les voix
puis clique sur **Générer la sélection**. Confirme le nombre de sessions payantes.
Privilégie des phrases courtes (la session de génération dure au maximum 16 secondes).
La clé OPENAI_API_KEY doit être disponible au lancement.

Clique sur une ligne puis utilise les flèches haut et bas pour comparer les voix.
Espace rejoue la prise et Échap arrête la lecture. Marque tes favoris avec ★.
Les WAV et les consignes restent dans auditions, hors du jeu et de Git.
Pour recommencer avec les mêmes paramètres, coche « Refaire aussi les prises existantes ».
Chaque nouvelle prise conserve les versions précédentes.

## Modifier une annonce de mode

Modifie le texte dans `annonces/annonces.json`, puis lance
`.\Marin.bat --annonce libre` ou `.\Marin.bat --annonce cherche`.
Ajoute `--simulation` pour vérifier le texte sans appel payant.
Une nouvelle prise met à jour uniquement cette annonce dans les deux banques.
Les anciens WAV restent disponibles. Relance le jeu et Regler.bat après la modification.
