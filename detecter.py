"""Détection d'activité vocale par énergie sur fenêtres de 10 ms."""
import argparse
import string

import numpy as np
import soundfile as sf

from sons import ROOT, index, sauver, charger

INDEX = index("originale")


def detecter(nom, pause, seuil=None):
    x, hz = sf.read(ROOT / nom, dtype="float32", always_2d=True)
    pas = round(hz / 100)
    blocs = np.pad(x, ((0, -len(x) % pas), (0, 0))).reshape(-1, pas, x.shape[1])
    db = 10*np.log10(1e-12 + np.mean(blocs**2, axis=(1, 2)))
    if seuil is None:
        seuil = np.percentile(db, 95) - 30
    actifs = np.flatnonzero(db > seuil)
    # Écarter les impulsions isolées avant de regrouper les syllabes.
    groupes = np.split(actifs, np.flatnonzero(np.diff(actifs) > 2) + 1)
    voix = [g for g in groupes if len(g) >= 3]
    if not voix:
        raise ValueError(f"Aucune voix détectée dans {nom}")
    indices = np.concatenate(voix)
    phrases = np.split(indices, np.flatnonzero(np.diff(indices) > pause) + 1)
    return [dict(origine=nom, debut=max(0, (int(g[0])-12)*pas),
                 fin=min(len(x), (int(g[-1])+19)*pas))
            for g in phrases if len(g) >= 8]


def analyser():
    data = {}
    for groupe, nom, pause, seuil in [
        ("lettres", "alphabet_processed.wav", 75, -45),
        ("positifs", "encouragements_processed.wav", 36, None),
        ("negatifs", "negatif_processed.wav", 36, None),
    ]:
        clips = detecter("originale/" + nom, pause, seuil)
        print(groupe, len(clips))
        if not clips or (groupe == "lettres" and len(clips) != 26):
            raise ValueError(f"Vérifie les pauses dans {nom} avant de continuer.")
        noms = string.ascii_uppercase if groupe == "lettres" else map(str, range(1, len(clips)+1))
        data[groupe] = dict(zip(noms, clips))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remplacer", action="store_true", help="Écraser les réglages manuels")
    args = parser.parse_args()
    chemin = INDEX if args.remplacer or not INDEX.exists() else INDEX.parent / "proposition.json"
    banque = analyser()
    banque["annonces"] = charger(INDEX if INDEX.exists() else index("marin"))["annonces"]
    sauver(banque, chemin)
    print(chemin)