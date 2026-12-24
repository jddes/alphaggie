"""Génération par lots, reprise automatique et activation facultative."""
import argparse
import asyncio
import hashlib
import json
import os
import banques
import wave
import voix

ROOT = voix.ROOT
OUT = ROOT / "marin"
INDEX = OUT / "plages.json"


def lire(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sauver(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
    tmp.replace(path)


def prise(path, pcm):
    if not pcm or len(pcm)%2 or not voix.bornes(pcm):
        raise ValueError("Prise vide ou invalide.")
    tmp = path.with_suffix(".tmp")
    with wave.open(str(tmp), "wb") as w:
        w.setparams((1, 2, voix.HZ, 0, "NONE", ""))
        w.writeframes(pcm)
    tmp.replace(path)


async def lot(mode):
    if mode == "activer":
        banques.activer("marin")
        print("Marin est active. Relance le jeu.")
        return
    cfg = lire(ROOT / "marin.json")
    style = cfg.pop("style")
    actuel = lire(INDEX) if INDEX.exists() else lire(banques.index("originale"))
    if cfg.keys() != actuel.keys() or any(cfg[g].keys()!=actuel[g].keys() for g in cfg):
        raise ValueError("Les événements de marin.json et plages.json diffèrent.")
    OUT.mkdir(exist_ok=True)
    banque = {}
    manque = 0
    for groupe, textes in cfg.items():
        banque[groupe] = {}
        for cle, texte in textes.items():
            code = hashlib.sha256((style+"\0"+texte).encode()).hexdigest()[:12]
            path = OUT / f"{groupe}-{cle}-{code}.wav"
            if not path.exists():
                manque += 1
                if mode != "generer":
                    continue
                if not os.getenv("OPENAI_API_KEY"):
                    raise SystemExit("Définis OPENAI_API_KEY puis relance Marin.bat.")
                print(groupe, cle, texte, flush=True)
                prise(path, await voix.produire(texte, "marin", style))
            with wave.open(str(path)) as w:
                n = w.getnframes()
                if w.getparams()[:3] != (1, 2, voix.HZ) or not n or len(w.readframes(n)) != 2*n:
                    raise ValueError(f"Fichier incomplet : {path}")
            origine = path.relative_to(ROOT).as_posix()
            ancien = actuel[groupe][cle]
            if ancien["origine"] == origine and 0 <= ancien["debut"] < ancien["fin"] <= n:
                banque[groupe][cle] = ancien
            else:
                banque[groupe][cle] = dict(origine=origine, debut=0, fin=n)
    if mode == "simulation":
        print(manque, "prise(s) à générer.")
        return
    if banque != actuel:
        sauver(INDEX, banque)
    print("Prises disponibles dans marin. Pour les utiliser : Choisir-voix.bat")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    opts = p.add_mutually_exclusive_group()
    opts.add_argument("--simulation", action="store_true")
    opts.add_argument("--activer", action="store_true")
    args = p.parse_args()
    asyncio.run(lot("simulation" if args.simulation else "activer" if args.activer else "generer"))