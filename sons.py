"""Plages en trames audio, début inclus et fin exclue."""
import io
import json
from pathlib import Path
import winsound

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "plages.json"


def verifier(clip, info):
    a, b = clip["debut"], clip["fin"]
    if type(a) != int or type(b) != int or not 0 <= a < b <= info.frames:
        raise ValueError(f"Plage incorrecte dans {clip['origine']} : {a} à {b}")


def charger(path=INDEX):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    infos = {}
    try:
        for groupe in ("lettres", "positifs", "negatifs"):
            if not isinstance(data[groupe], dict) or not data[groupe]:
                raise ValueError(f"Groupe vide : {groupe}")
            for clip in data[groupe].values():
                nom = clip["origine"]
                if nom not in infos:
                    infos[nom] = sf.info(ROOT / nom)
                verifier(clip, infos[nom])
    except (KeyError, TypeError, RuntimeError) as e:
        raise ValueError(f"Vérifie plages.json et les fichiers WAV. {e}") from e
    return data


def sauver(data, path=INDEX):
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    tmp.replace(path)


def extrait(clip):
    with sf.SoundFile(ROOT / clip["origine"]) as f:
        verifier(clip, f)
        f.seek(clip["debut"])
        x = f.read(clip["fin"] - clip["debut"], dtype="float32")
        buf = io.BytesIO()
        sf.write(buf, np.clip(x, -1, 1), f.samplerate, format="WAV", subtype="PCM_16")
        return buf.getvalue()


def jouer(clip):
    winsound.PlaySound(extrait(clip), winsound.SND_MEMORY | winsound.SND_NODEFAULT)
