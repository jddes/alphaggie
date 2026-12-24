"""Le jeu des lettres — Python pour Windows."""
import json
import random
import tkinter as tk
import sons
import io
import os
import clavier

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
from pygame import mixer, error as ErreurAudio
from pathlib import Path
from string import ascii_uppercase
from tkinter import messagebox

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
    return lettres, banque, cfg.get("plein_ecran") is True, cfg.get("filtre_clavier") is True


class Jeu:
    def __init__(self, fenetre, lettres, banque, plein, filtre=False):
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
        self.rappel = fenetre.after(150, self.suivante)

    def fermer(self):
        if self.filtre:
            self.filtre.liberer()
        if self.rappel:
            self.f.after_cancel(self.rappel)
        mixer.quit()
        self.f.destroy()

    def dessiner(self):
        if not self.cible:
            return
        c = self.c
        c.delete("all")
        x, y = c.winfo_width()/2, c.winfo_height()/2
        s = min(x, y)
        succes = self.etat == "bravo"
        c.configure(bg="#48E5A1" if succes else self.fond)
        taille = 1.65 if self.cible not in "WM" else 1.48
        c.create_text(x, y-.025*s, text=self.cible, fill="#102453",
                      font=("Arial", -max(1, int(taille*s)), "bold"))

    def jouer(self, cle, suite):
        self.libre = False
        self.dessiner()
        if cle in self.banque["lettres"]:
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
        if self.libre:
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
        elif event.char and event.char.isprintable():
            if event.char.upper() == self.cible and self.etat != "bravo":
                self.etat = "bravo"
                self.jouer("bravo", self.avancer)
            elif self.libre:
                self.etat = "encore"
                self.jouer("encore", self.attendre_touche)


if __name__ == "__main__":
    racine = tk.Tk()
    try:
        jeu = Jeu(racine, *configuration())
    except ErreurAudio:
        messagebox.showerror("Son indisponible", "Vérifie le périphérique audio de Windows.")
        racine.destroy()
    except (ValueError, OSError) as erreur:
        messagebox.showerror("Configuration", str(erreur) if type(erreur) is ValueError
                             else "Vérifie config.json et plages.json.")
        racine.destroy()
    else:
        racine.mainloop()