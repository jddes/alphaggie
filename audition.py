"""Comparaison locale de prises GPT-Live pour Alphaggie."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from typing import get_args
import wave
import winsound

from openai.types.live.built_in_voice import BuiltInVoice
import voix

DOSSIER = voix.ROOT / "auditions"
VOIX = get_args(BuiltInVoice)
FOND, ENCRE, VERT = "#f2f6fa", "#172d49", "#00685e"


def ecrire(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def historique():
    for path in sorted(DOSSIER.glob("*.json"), reverse=True):
        try:
            info = json.loads(path.read_text(encoding="utf8"))
            if not isinstance(info, dict) or not all(isinstance(info.get(k), str)
                    for k in ("texte", "style", "voix", "date")):
                continue
            with wave.open(str(path.with_suffix(".wav"))) as wav:
                if wav.getnframes():
                    yield path.stem, info
        except (OSError, ValueError, EOFError, wave.Error):
            continue


def generer(nom, texte, style):
    pcm = asyncio.run(voix.produire(texte, nom, style))
    if not pcm or len(pcm) % 2:
        raise ValueError("Audio vide ou incomplet.")
    date = datetime.now()
    ident = date.strftime("%Y%m%d-%H%M%S-%f-") + nom
    info = dict(voix=nom, texte=texte, style=style, date=date.strftime("%d/%m %H:%M:%S"))
    path = DOSSIER / (ident + ".wav")
    with path.open("xb") as f, wave.open(f, "wb") as wav:
        wav.setparams((1, 2, voix.HZ, 0, "NONE", ""))
        wav.writeframes(pcm)
    ecrire(path.with_suffix(".json"), info)
    return ident, info


class Atelier:
    def __init__(self, f):
        DOSSIER.mkdir(exist_ok=True)
        self.f = f
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.file = []
        self.travail = None
        self.prises = dict(historique())
        self.selection = {}
        f.title("Alphaggie  •  Studio des voix")
        f.geometry("1050x790")
        f.minsize(870, 710)
        f.configure(bg=FOND)
        f.protocol("WM_DELETE_WINDOW", self.fermer)
        s = ttk.Style(f)
        s.theme_use("clam")
        s.configure(".", font=("Segoe UI", 10), background=FOND, foreground=ENCRE)
        s.configure("Titre.TLabel", font=("Segoe UI", 19, "bold"))
        s.configure("Fort.TLabel", font=("Segoe UI", 11, "bold"))
        s.configure("TButton", padding=(10, 5))
        s.configure("Go.TButton", background=VERT, foreground="white")
        s.map("Go.TButton", background=[("disabled", "#738597"), ("active", "#005149")])
        s.configure("Treeview", rowheight=30, fieldbackground="white", background="white")
        s.map("Treeview", background=[("selected", VERT)], foreground=[("selected", "white")])
        zone = ttk.Frame(f, padding=(22, 12))
        zone.pack(fill="both", expand=True)

        def ligne():
            cadre = ttk.Frame(zone)
            cadre.pack(fill="x", pady=4)
            return cadre

        def bouton(parent, texte, cmd, style="TButton"):
            b = ttk.Button(parent, text=texte, command=cmd, style=style)
            b.pack(side="left", padx=(0, 6))
            return b

        def champ(titre, valeur, hauteur):
            ttk.Label(zone, text=titre, style="Fort.TLabel").pack(anchor="w", pady=(4, 2))
            t = tk.Text(zone, height=hauteur, width=1, wrap="word", font=("Segoe UI", 11),
                        padx=9, pady=5, relief="flat", fg=ENCRE, undo=True)
            t.pack(fill="x")
            t.insert("1.0", valeur)
            return t

        haut = ligne()
        ttk.Label(haut, text="Studio des voix", style="Titre.TLabel").pack(side="left")
        ttk.Label(haut, text="GPT-Live 1.2    /    Voix générées par IA").pack(side="right")
        self.texte = champ("Texte à prononcer", "B, comme bébé !", 2)
        self.style = champ("Consigne de jeu et de prononciation", voix.STYLE, 4)
        choix = ligne()
        ttk.Label(choix, text="Voix à comparer     ", style="Fort.TLabel").pack(side="left")
        bouton(choix, "Toutes", lambda: self.cocher(True))
        bouton(choix, "Aucune", lambda: self.cocher(False))
        self.forcer = tk.BooleanVar()
        ttk.Checkbutton(choix, text="Refaire aussi les prises existantes",
                        variable=self.forcer).pack(side="right")
        grille = ligne()
        for i, nom in enumerate(VOIX):
            var = tk.BooleanVar(value=nom in ("marin", "coral", "shimmer", "sage"))
            self.selection[nom] = var
            grille.columnconfigure(i % 6, weight=1)
            ttk.Checkbutton(grille, text=nom.capitalize(), variable=var).grid(
                row=i//6, column=i%6, sticky="w", pady=1)
        actions = ligne()
        self.go = bouton(actions, "Générer la sélection", self.lancer, "Go.TButton")
        self.stop = bouton(actions, "Arrêter après cette prise", self.arreter)
        self.stop.configure(state="disabled")
        ttk.Label(actions, text="API payante  •  Réécoute gratuite et hors ligne").pack(side="right")
        self.etat = ttk.Label(zone, foreground=VERT, text="Prêt. Choisis un texte court et quelques voix.")
        self.etat.pack(anchor="w", pady=3)
        barre = ligne()
        ttk.Label(barre, text="Prises    ", style="Fort.TLabel").pack(side="left")
        self.filtre = tk.BooleanVar()
        ttk.Checkbutton(barre, text="Favoris uniquement", variable=self.filtre,
                        command=self.afficher).pack(side="left")
        ttk.Label(barre, text="Un clic ou ↑ ↓ pour écouter   •   Espace pour rejouer   •   Échap pour arrêter").pack(side="right")
        liste = ttk.Frame(zone)
        liste.pack(fill="both", expand=True)
        self.table = ttk.Treeview(liste, columns=("voix", "texte", "style", "date"),
                                  show="headings", selectmode="browse", height=5)
        for cle, titre, largeur in [("voix", "Voix", 130), ("texte", "Texte", 240),
                                    ("style", "Consigne", 260), ("date", "Prise", 135)]:
            self.table.heading(cle, text=titre, anchor="w")
            self.table.column(cle, width=largeur, stretch=cle in ("texte", "style"))
        asc = ttk.Scrollbar(liste, command=self.table.yview)
        self.table.configure(yscrollcommand=asc.set)
        asc.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.ecouter)
        self.table.bind("<space>", self.ecouter)
        f.bind("<Escape>", lambda e: self.silence())
        bas = ligne()
        bouton(bas, "Réécouter", self.ecouter)
        bouton(bas, "Stop", self.silence)
        bouton(bas, "★ Favori", self.favori)
        bouton(bas, "Reprendre le texte et la consigne", self.reprendre)
        bouton(bas, "Ouvrir le dossier", lambda: os.startfile(DOSSIER))
        self.afficher()

    def cocher(self, valeur):
        for var in self.selection.values():
            var.set(valeur)

    def afficher(self):
        self.table.delete(*self.table.get_children())
        for ident in self.prises:
            self.inserer(ident, "end")

    def inserer(self, ident, position):
        p = self.prises[ident]
        if self.filtre.get() and not p.get("favori"):
            return
        self.table.insert("", position, iid=ident, values=(
            ("★ " if p.get("favori") else "") + p["voix"].capitalize(),
            " ".join(p["texte"].split()), " ".join(p["style"].split()), p["date"]))

    def courant(self):
        return next(iter(self.table.selection()), None)

    def ecouter(self, event=None):
        ident = self.courant()
        if ident:
            self.table.focus_set()
            try:
                winsound.PlaySound(str(DOSSIER / (ident+".wav")),
                                   winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except RuntimeError:
                messagebox.showerror("Lecture", "Impossible de lire cette prise.")
        return "break"

    def silence(self):
        winsound.PlaySound(None, 0)

    def favori(self):
        ident = self.courant()
        if ident:
            p = self.prises[ident]
            p["favori"] = not p.get("favori")
            ecrire(DOSSIER / (ident+".json"), p)
            if self.filtre.get() and not p["favori"]:
                self.table.delete(ident)
            else:
                self.table.set(ident, "voix", ("★ " if p["favori"] else "") + p["voix"].capitalize())

    def reprendre(self):
        ident = self.courant()
        if ident:
            for champ, cle in ((self.texte, "texte"), (self.style, "style")):
                champ.delete("1.0", "end")
                champ.insert("1.0", self.prises[ident][cle])

    def lancer(self):
        texte, style = (t.get("1.0", "end-1c").strip() for t in (self.texte, self.style))
        noms = [n for n, v in self.selection.items() if v.get()]
        if not texte or not style or not noms:
            self.etat.configure(text="Indique un texte, une consigne et au moins une voix.")
            return
        existants = {p["voix"] for k, p in self.prises.items()
                     if (p["texte"], p["style"]) == (texte, style) and (DOSSIER / (k+".wav")).exists()}
        attente = [n for n in noms if self.forcer.get() or n not in existants]
        if not attente:
            self.etat.configure(text="Toutes ces prises existent déjà. Coche « Refaire » pour une nouvelle version.")
            return
        if not os.getenv("OPENAI_API_KEY"):
            messagebox.showerror("Clé absente", "Définis OPENAI_API_KEY puis relance le studio.")
            return
        if not messagebox.askokcancel("Génération payante",
                f"Créer {len(attente)} prise(s) via l’API OpenAI ?\n\n" + ", ".join(attente)
                + "\n\nUne session facturée par voix. Le texte et la consigne seront envoyés à OpenAI."):
            return
        self.file = [(n, texte, style) for n in attente]
        self.total = len(attente)
        self.filtre.set(False)
        self.afficher()
        self.go.configure(state="disabled")
        self.stop.configure(state="normal")
        self.suivante()

    def suivante(self):
        if not self.file:
            self.fin("Prises enregistrées. Clique sur une ligne pour écouter.")
            return
        args = self.file.pop(0)
        self.etat.configure(text=f"Enregistrement de {args[0].capitalize()}   •   {self.total-len(self.file)} / {self.total}")
        self.travail = self.pool.submit(generer, *args)
        self.f.after(100, self.verifier)

    def verifier(self):
        if not self.travail.done():
            self.f.after(100, self.verifier)
            return
        try:
            ident, info = self.travail.result()
        except Exception as err:
            self.fin("Série interrompue. Les prises terminées sont conservées.")
            detail = str(err).replace(os.getenv("OPENAI_API_KEY") or "___", "***")
            messagebox.showerror("Génération impossible", detail[:450] or "Délai dépassé. Essaie un texte plus court.")
            return
        self.prises = {ident: info, **self.prises}
        self.inserer(ident, 0)
        self.suivante()

    def arreter(self):
        self.file.clear()
        self.etat.configure(text="Arrêt après la prise en cours…")

    def fin(self, texte):
        self.travail = None
        self.file.clear()
        self.go.configure(state="normal")
        self.stop.configure(state="disabled")
        self.etat.configure(text=texte)

    def fermer(self):
        self.arreter()
        self.silence()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.f.destroy()


if __name__ == "__main__":
    racine = tk.Tk()
    studio = Atelier(racine)
    racine.mainloop()
