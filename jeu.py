"""Le jeu des lettres — Python pour Windows."""
import argparse
import time
import json
import random
import tkinter as tk
import sons
import io
import os
import clavier

import warnings
from pathlib import Path
from string import ascii_uppercase
from tkinter import messagebox

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# Pygame 2.6.1 tente cet import facultatif même pour le mixeur seul.
with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message=r"^pkg_resources is deprecated as an API\.",
                            category=UserWarning, module=r"^pygame\.pkgdata$")
    from pygame import mixer, error as ErreurAudio

ROOT = Path(__file__).resolve().parent
FONDS = ("#FFD34D", "#67CFFF", "#FFA779", "#C3A3FF")


def configuration():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
    if not isinstance(cfg, dict):
        raise ValueError("Vérifie le format de config.json.")
    lettres = cfg.get("lettres")
    if not isinstance(lettres, list) or not lettres or any(
        not isinstance(x, str) or len(x) != 1 or x.upper() not in set(ascii_uppercase)
        for x in lettres
    ):
        raise ValueError("Choisis au moins une lettre de A à Z dans config.json.")
    lettres = list(dict.fromkeys(x.upper() for x in lettres))
    banque = sons.charger()
    if not set(lettres).issubset(banque["lettres"]):
        raise ValueError("Lettre absente de plages.json.")
    objectif = cfg.get("lettres_a_trouver", 10)
    minutes = cfg.get("minutes_libres", 2)
    if type(objectif) is not int or objectif < 1:
        raise ValueError("lettres_a_trouver doit être un entier positif.")
    if type(minutes) not in (int, float) or not 1 <= minutes * 60000 <= 2147483647:
        raise ValueError("Vérifie la durée minutes_libres dans config.json.")
    return (lettres, banque, cfg.get("plein_ecran") is True,
            cfg.get("filtre_clavier") is True, objectif, round(minutes * 60000))


class Jeu:
    def __init__(self, fenetre, lettres, banque, plein, filtre=False,
                 objectif=10, duree=120000, mode="cherche"):
        self.mode = mode
        self.phase = None
        self.debut_libre = self.actualisation = None
        self.objectif, self.duree = objectif, duree
        self.trouvees = 0
        self.minuteur = None
        self.f = fenetre
        self.lettres, self.banque = lettres, banque
        self.sac = []
        self.cible = self.etat = None
        self.fond = FONDS[0]
        self.pressees = set()
        self.libre = False
        mixer.init(frequency=48000, buffer=512)
        self.canal = mixer.Channel(0)
        self.rappel = None
        self.filtre = clavier.Filtre(fenetre) if filtre else None
        fenetre.title("À toi de jouer !")
        fenetre.geometry("850x680")
        fenetre.minsize(420, 360)
        fenetre.attributes("-fullscreen", plein)
        self.c = tk.Canvas(fenetre, bg=self.fond, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.c.bind("<Configure>", lambda e: self.dessiner())
        self.c.bind("<Button-1>", lambda e: self.repeter())
        fenetre.bind("<KeyPress>", self.touche)
        fenetre.bind("<KeyRelease>", lambda e: self.pressees.discard(e.keycode))
        fenetre.bind("<FocusOut>", lambda e: self.pressees.clear())
        fenetre.protocol("WM_DELETE_WINDOW", self.fermer)
        self.rappel = fenetre.after(150, self.changer, "libre" if mode == "libre" else "cherche")

    def changer(self, phase):
        self.phase = phase
        self.trouvees = 0
        self.cible = None
        self.etat = "titre"
        self.fond = "#67CFFF" if phase == "libre" else "#FFD34D"
        self.jouer(phase, self.commencer_libre if phase == "libre" else self.suivante)

    def commencer_libre(self):
        self.etat = None
        self.libre = True
        if self.mode == "alternance":
            # Ce minuteur reste indépendant des lectures déclenchées par les touches.
            self.debut_libre = time.monotonic()
            self.minuteur = self.f.after(self.duree, self.retour)
            self.actualiser()

    def progression(self):
        def chrono(secondes):
            return f"{secondes // 60}:{secondes % 60:02d}"

        total = chrono((self.duree + 999) // 1000)
        if self.phase == "libre":
            ecoule = 0 if self.debut_libre is None else int(time.monotonic() - self.debut_libre)
            return f"Cherche et trouve {self.objectif}  ·  ▶ Jeu libre {chrono(ecoule)} / {total}"
        return f"▶ Cherche et trouve {self.trouvees}/{self.objectif}  ·  Jeu libre {total}"

    def actualiser(self):
        self.c.itemconfigure("progression", text=self.progression())
        self.actualisation = self.f.after(1000, self.actualiser)

    def arreter_affichage(self):
        if self.actualisation:
            self.f.after_cancel(self.actualisation)
        self.debut_libre = self.actualisation = None

    def retour(self):
        self.arreter_affichage()
        self.minuteur = None
        self.changer("cherche")

    def fermer(self):
        self.arreter_affichage()
        if self.filtre:
            self.filtre.liberer()
        if self.rappel:
            self.f.after_cancel(self.rappel)
        if self.minuteur:
            self.f.after_cancel(self.minuteur)
        mixer.quit()
        self.f.destroy()

    def dessiner(self):
        c = self.c
        c.delete("all")
        x, y = c.winfo_width()/2, c.winfo_height()/2
        s = min(x, y)
        succes = self.etat == "bravo"
        c.configure(bg="#48E5A1" if succes else self.fond)
        if self.mode == "alternance":
            c.create_text(12, 10, anchor="nw", text=self.progression(), tags="progression",
                          font=("Segoe UI", -14), fill="#243958")
        if not self.cible:
            return
        taille = 1.65 if self.cible not in "WM" else 1.48
        c.create_text(x, y-.025*s, text=self.cible, fill="#102453",
                      font=("Arial", -max(1, int(taille*s)), "bold"))

    def jouer(self, cle, suite):
        self.libre = False
        self.dessiner()
        if cle in self.banque["annonces"]:
            clip = self.banque["annonces"][cle]
        elif cle in self.banque["lettres"]:
            clip = self.banque["lettres"][cle]
        else:
            groupe = "negatifs" if cle == "encore" else "positifs"
            clip = random.choice(list(self.banque[groupe].values()))
        if self.rappel:
            self.f.after_cancel(self.rappel)
        try:
            # Un seul canal : une réussite remplace immédiatement le son en cours.
            self.canal.play(mixer.Sound(file=io.BytesIO(sons.extrait(clip))))
        except (OSError, RuntimeError, ValueError):
            messagebox.showerror("Son indisponible", f"Impossible de lire {clip['origine']}.")
            self.fermer()
            return

        def attendre():
            self.rappel = None
            if self.canal.get_busy():
                self.rappel = self.f.after(20, attendre)
            else:
                suite()
        attendre()

    def avancer(self):
        if self.mode == "alternance" and self.trouvees >= self.objectif:
            self.rappel = self.f.after(450, self.changer, "libre")
        else:
            self.rappel = self.f.after(450, self.suivante)

    def suivante(self):
        if not self.sac:
            self.sac = self.lettres.copy()
            random.shuffle(self.sac)
            if len(self.sac) > 1 and self.sac[-1] == self.cible:
                self.sac[0], self.sac[-1] = self.sac[-1], self.sac[0]
        self.fond = random.choice([fond for fond in FONDS if fond != self.fond])
        self.cible = self.sac.pop()
        self.annoncer()

    def annoncer(self):
        self.etat = None
        self.jouer(self.cible, self.attendre_touche)

    def attendre_touche(self):
        self.libre = True

    def repeter(self):
        if self.libre and self.cible:
            self.annoncer()

    def touche(self, event):
        if event.keycode in self.pressees:
            return
        self.pressees.add(event.keycode)
        if event.keysym == "Escape":
            self.fermer()
        elif event.keysym == "F11":
            self.f.attributes("-fullscreen", not self.f.attributes("-fullscreen"))
        elif event.keysym == "space":
            self.repeter()
        elif self.phase == "libre":
            lettre = event.char.upper()
            if lettre in self.banque["lettres"]:
                if self.etat == "titre":
                    self.commencer_libre()
                self.cible = lettre
                self.fond = random.choice([fond for fond in FONDS if fond != self.fond])
                self.annoncer()
        elif self.cible and event.char and event.char.isprintable():
            if event.char.upper() == self.cible and self.etat != "bravo":
                self.trouvees += 1
                self.etat = "bravo"
                self.jouer("bravo", self.avancer)
            elif self.libre:
                self.etat = "encore"
                self.jouer("encore", self.attendre_touche)


MODES = {
    "cherche": "Cherche et trouve",
    "libre": "Le clavier magique",
    "alternance": "Tour à tour",
}


def arguments():
    aide = """Alphaggie — Jeu des lettres
Utilisation : python jeu.py [--mode {cherche,libre,alternance}]

  cherche      Cherche et trouve : tape la lettre affichée (par défaut).
  libre        Le clavier magique : tape une lettre de A à Z pour l’entendre.
  alternance   Tour à tour : alterne recherche et jeu libre selon config.json.

Espace ou clic pour réécouter   |   F11 pour le plein écran   |   Échap pour quitter
-h ou --help pour afficher cette aide sans lancer le jeu."""
    parser = argparse.ArgumentParser(add_help=False, usage="python jeu.py [--mode {cherche,libre,alternance}]")
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument("--mode", choices=MODES, default="cherche")
    args = parser.parse_args()
    print(aide, flush=True)
    if args.help:
        parser.exit()
    print(f"Mode actif : {MODES[args.mode]}", flush=True)
    return args


if __name__ == "__main__":
    args = arguments()
    racine = tk.Tk()
    try:
        jeu = Jeu(racine, *configuration(), mode=args.mode)
    except ErreurAudio:
        messagebox.showerror("Son indisponible", "Vérifie le périphérique audio de Windows.")
        racine.destroy()
    except (ValueError, OSError) as erreur:
        messagebox.showerror("Configuration", str(erreur) if type(erreur) is ValueError
                             else "Vérifie config.json et plages.json.")
        racine.destroy()
    else:
        racine.mainloop()