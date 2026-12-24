"""Réglage non destructif des sons du jeu."""
import tkinter as tk
from tkinter import ttk, messagebox
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

import sons


class Editeur:
    def __init__(self, f):
        self.f = f
        self.index = sons.index()
        f.title(f"Atelier sonore • {self.index.parent.name.capitalize()}")
        f.geometry("1000x500")
        f.minsize(760, 400)
        self.data = sons.charger(self.index)
        self.clips = {}
        for groupe, titre in (("lettres", "Lettre"), ("positifs", "Encouragement"),
                              ("negatifs", "Nouvel essai"), ("annonces", "Mode")):
            for nom, clip in self.data[groupe].items():
                self.clips[f"{titre}  {nom}"] = clip
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.son = None
        self.origine = None
        self.actif = "debut"
        barre = ttk.Frame(f, padding=14)
        barre.pack(fill="x")
        self.choix = ttk.Combobox(barre, values=list(self.clips), state="readonly", width=24)
        self.choix.pack(side="left")
        self.choix.bind("<<ComboboxSelected>>", lambda e: self.ouvrir(self.choix.current()))
        self.titre = ttk.Label(barre)
        self.titre.pack(side="left", padx=12)
        ttk.Button(barre, text="Vue entière", command=lambda: self.cadrer(True)).pack(side="right")
        ttk.Button(barre, text="Centrer", command=self.cadrer).pack(side="right")
        self.c = tk.Canvas(f, bg="#142336", highlightthickness=0, cursor="sb_h_double_arrow")
        self.c.pack(fill="both", expand=True, padx=14)
        self.c.bind("<Configure>", lambda e: self.dessiner())
        self.c.bind("<Button-1>", self.pointer)
        self.c.bind("<B1-Motion>", self.glisser)
        self.c.bind("<ButtonRelease-1>", lambda e: self.enregistrer())
        self.info = ttk.Label(f, font=("Consolas", 11))
        self.info.pack(pady=8)
        bas = ttk.Frame(f, padding=10)
        bas.pack(fill="x")
        for texte, cmd in [("‹ Précédent", lambda: self.ouvrir(self.i-1)),
                           ("Écouter", self.ecouter), ("Suivant ›", lambda: self.ouvrir(self.i+1)),
                           ("Annuler les retouches", self.annuler)]:
            ttk.Button(bas, text=texte, command=cmd).pack(side="left", padx=3)
        self.etat = ttk.Label(bas)
        self.etat.pack(side="right")
        ttk.Label(f, text="Glisse un curseur  •  ← →  10 ms  •  Maj + flèche  1 échantillon  •  "
                  "Espace  écouter  •  Page ↑ ↓  changer de son").pack(pady=(0, 12))
        for touche, cmd in {"space": self.ecouter, "Next": lambda: self.ouvrir(self.i+1),
                            "Prior": lambda: self.ouvrir(self.i-1)}.items():
            f.bind("<"+touche+">", lambda e, fn=cmd: fn())
        for touche, sens in [("Left", -1), ("Right", 1)]:
            f.bind("<"+touche+">", lambda e, d=sens: self.pas(d, e.state & 1))
        f.protocol("WM_DELETE_WINDOW", self.fermer)
        self.ouvrir(0)

    def fermer(self):
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.f.destroy()

    def ouvrir(self, i):
        if not 0 <= i < len(self.clips):
            return
        self.i = i
        self.choix.current(i)
        self.clip = self.clips[self.choix.get()]
        self.initial = self.clip.copy()
        self.actif = "debut"
        nom = self.clip["origine"]
        if nom != self.origine:
            x, self.hz = sf.read(sons.ROOT / nom, dtype="float32", always_2d=True)
            self.signal = np.max(np.abs(x), axis=1)
            self.origine = nom
        self.titre.config(text=f"{i+1} / {len(self.clips)}    {nom}    {self.hz} Hz")
        self.etat.config(text="Sauvegarde automatique")
        self.c.focus_set()
        self.cadrer()
        self.ecouter()

    def cadrer(self, tout=False):
        marge = round(.65*self.hz)
        self.a = 0 if tout else max(0, self.clip["debut"]-marge)
        self.b = len(self.signal) if tout else min(len(self.signal), self.clip["fin"]+marge)
        self.dessiner()

    def dessiner(self):
        c = self.c
        w, h = max(2, c.winfo_width()), c.winfo_height()
        c.delete("all")
        n = min(w, self.b-self.a)
        indices = np.linspace(self.a, self.b, n, endpoint=False, dtype=int)
        pics = np.maximum.reduceat(self.signal[self.a:self.b], indices-self.a)
        pics = pics * max(1, h/2-40) / max(.001, pics.max())
        self.echelle = (self.b-self.a)/w
        x, y = [(self.clip[k]-self.a)/self.echelle for k in ("debut", "fin")]
        c.create_rectangle(x, 0, y, h, fill="#214957", outline="")
        points = [(i*w/n, h/2-p) for i, p in enumerate(pics)]
        points.extend([(i*w/n, h/2+pics[i]) for i in reversed(range(n))])
        c.create_polygon(points, fill="#85dfce")
        for i in range(1, 6):
            t = (self.a+(self.b-self.a)*i/6)/self.hz
            c.create_text(w*i/6, h-14, text=f"{t:.2f} s", fill="#e0edfa")
        for k, pos, couleur, texte in [("debut", x, "#ffe084", "Début"), ("fin", y, "#ff9c94", "Fin")]:
            c.create_line(pos, 0, pos, h, fill=couleur, width=4 if self.actif == k else 2)
            c.create_text(min(w-32, max(32, pos)), 16, text=texte, fill=couleur,
                          font=("Segoe UI", 10, "bold"))
        a, b = self.clip["debut"], self.clip["fin"]
        self.info.config(text=f"Début {a} ({a/self.hz:.3f} s)    Fin {b} ({b/self.hz:.3f} s)"
                         f"    Durée {(b-a)/self.hz:.3f} s")

    def pointer(self, e):
        self.c.focus_set()
        pos = self.a + e.x*self.echelle
        self.actif = min(("debut", "fin"), key=lambda k: abs(self.clip[k]-pos))
        self.dessiner()

    def glisser(self, e):
        self.deplacer(round(self.a+e.x*self.echelle))

    def deplacer(self, pos):
        if self.actif == "debut":
            self.clip["debut"] = max(self.a, min(pos, self.clip["fin"]-1))
        else:
            self.clip["fin"] = min(self.b, max(pos, self.clip["debut"]+1))
        self.dessiner()

    def pas(self, sens, fin):
        self.deplacer(self.clip[self.actif]+sens*(1 if fin else round(.01*self.hz)))
        self.enregistrer()

    def annuler(self):
        self.clip.update(self.initial)
        self.cadrer()
        self.enregistrer()

    def enregistrer(self):
        try:
            sons.sauver(self.data, self.index)
            self.etat.config(text="Enregistré dans plages.json")
        except OSError as err:
            messagebox.showerror("Échec de la sauvegarde", str(err))

    def ecouter(self):
        self.c.focus_set()
        if self.son:
            self.son.cancel()
        self.son = self.pool.submit(sons.jouer, self.clip.copy())
        self.surveiller(self.son)

    def surveiller(self, son):
        if son is not self.son:
            return
        if not son.done():
            self.f.after(60, self.surveiller, son)
        elif son.exception():
            messagebox.showerror("Lecture impossible", str(son.exception()))


if __name__ == "__main__":
    racine = tk.Tk()
    atelier = Editeur(racine)
    racine.mainloop()