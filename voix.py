"""Prises de voix facultatives pour Alphaggie. Python 3.11+."""
import argparse
import banques
from array import array
import asyncio
import base64
import json
import os
from pathlib import Path
import shutil
import sys
import uuid
import wave

ROOT = Path(__file__).resolve().parent
DOSSIER = ROOT / "prises"
HZ = 24000
STYLE = ("Parle en français avec une voix féminine souriante, vibrante et joyeuse, "
         "comme si tu jouais avec un tout-petit. Articule le nom français de la lettre, "
         "fais une petite pause, puis dis la suite avec enthousiasme. "
         "Ne salue pas, ne commente pas et ne répète rien. Après la phrase, reste silencieuse.")


async def silence(conn):
    # Le flux Live progresse en temps réel. Aucun accès au microphone.
    bloc = base64.b64encode(bytes(2400)).decode()
    while True:
        await conn.session.input_audio.append(audio=bloc)
        await asyncio.sleep(.05)


def bornes(pcm):
    valeurs = array("h", pcm)
    if sys.byteorder != "little":
        valeurs.byteswap()
    actifs = [i for i in range(0, len(valeurs), 240)
              if max(map(abs, valeurs[i:i+240])) > 250]
    if not actifs:
        return None
    return max(0, actifs[0]-2880), actifs[-1]+240


async def enregistrer(conn, texte, voix, style):
    await conn.session.start(session={
        "model": "gpt-live-1.2", "instructions": style,
        "audio": {"format": {"type": "audio/pcm", "rate": HZ}, "output": {"voice": voix}},
        "delegation": {"type": "client"},
    })
    pcm = bytearray()
    flux = None
    termine = False
    try:
        events = aiter(conn)
        while True:
            try:
                ev = await asyncio.wait_for(anext(events), 2.5 if bornes(pcm) else 12)
            except TimeoutError:
                if not bornes(pcm):
                    raise
                termine = True
                break
            except StopAsyncIteration:
                break
            if ev.type == "session.started":
                await conn.session.instructions.append(
                    content=f"Lis exactement une seule fois le texte entre les balises : <say>{texte}</say>",
                    delegation_id=None)
                flux = asyncio.create_task(silence(conn))
            elif ev.type in ("error", "session.error"):
                raise RuntimeError(str(ev.error))
            elif ev.type == "session.output_audio.delta":
                pcm.extend(base64.b64decode(ev.delta))
                plage = bornes(pcm)
                if plage and len(pcm)//2 - plage[1] >= HZ * 1.4:
                    termine = True
                    break
            elif ev.type == "session.closed":
                break
    finally:
        if flux:
            flux.cancel()
            await asyncio.gather(flux, return_exceptions=True)
    if not termine:
        raise RuntimeError("Prise incomplète.")
    await conn.session.close()
    return pcm[2*plage[0]:2*(plage[1]+4800)]


async def produire(texte, voix, style):
    from openai import AsyncOpenAI
    async with AsyncOpenAI() as client:
        async with client.live.connect() as conn:
            async with asyncio.timeout(16):
                return await enregistrer(conn, texte, voix, style)


def sauvegarder(lettre, pcm):
    DOSSIER.mkdir(exist_ok=True)
    chemin = DOSSIER / f"{lettre}-{uuid.uuid4().hex[:8]}.wav"
    with chemin.open("xb") as fichier, wave.open(fichier, "wb") as wav:
        wav.setparams((1, 2, HZ, 0, "NONE", ""))
        wav.writeframes(pcm)
    return chemin


def appliquer(lettre, chemin):
    chemin = chemin.resolve(strict=True)
    if chemin.parent != DOSSIER.resolve() or not chemin.name.startswith(lettre+"-"):
        raise ValueError("Choisis une prise de cette lettre dans le dossier prises.")
    with wave.open(str(chemin)) as wav:
        n = wav.getnframes()
        if not n or len(wav.readframes(n)) != n*2 or wav.getparams()[:3] != (1, 2, HZ):
            raise ValueError("Prise invalide.")
    index = banques.index()
    data = json.loads(index.read_text(encoding="utf-8-sig"))
    if lettre not in data["lettres"]:
        raise ValueError("Lettre absente de plages.json.")
    data["lettres"][lettre] = dict(origine=chemin.relative_to(ROOT).as_posix(), debut=0, fin=n)
    copie = DOSSIER / f"avant-{lettre}-{uuid.uuid4().hex[:8]}.json"
    shutil.copyfile(index, copie)
    tmp = index.with_suffix(".voix.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    tmp.replace(index)
    print("Réglages précédents conservés dans", copie)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lettre", type=str.upper, choices=list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    choix = p.add_mutually_exclusive_group(required=True)
    choix.add_argument("--mot")
    choix.add_argument("--appliquer", type=Path)
    p.add_argument("--voix", default="marin")
    p.add_argument("--style", default=STYLE)
    p.add_argument("--simulation", action="store_true")
    args = p.parse_args()
    if args.appliquer:
        if args.simulation:
            p.error("La simulation est réservée à la génération.")
        appliquer(args.lettre, args.appliquer)
        return
    texte = f"{args.lettre}, comme {args.mot.strip()} !"
    print(args.voix, args.style, texte, sep="\n")
    if args.simulation:
        return
    if not os.getenv("OPENAI_API_KEY"):
        p.error("Définis OPENAI_API_KEY dans ton environnement.")
    try:
        pcm = asyncio.run(produire(texte, args.voix, args.style))
    except TimeoutError:
        p.error("Aucune prise complète en 16 secondes. Aucun changement dans le jeu.")
    chemin = sauvegarder(args.lettre, pcm)
    print("Écoute la prise. Si elle te plaît, lance ensuite :")
    print(f'voix.bat {args.lettre} --appliquer "{chemin.relative_to(ROOT)}"')
    os.startfile(chemin)


if __name__ == "__main__":
    main()