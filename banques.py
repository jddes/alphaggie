"""Sélection locale de la voix, sans génération ni copie de plages."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHOIX = ROOT / "voix-active.txt"
NOMS = {"originale": "Voix originale", "marin": "Marin"}


def index(nom=None):
    if nom is None:
        nom = CHOIX.read_text(encoding="utf8").strip() if CHOIX.exists() else "originale"
    if nom not in NOMS:
        raise ValueError("Sélection inconnue. Relance Choisir-voix.bat.")
    return ROOT / nom / "plages.json"


def activer(nom):
    data = json.loads(index(nom).read_text(encoding="utf-8-sig"))
    for groupe in ("lettres", "positifs", "negatifs"):
        if not data.get(groupe):
            raise ValueError(f"Groupe absent : {groupe}")
        for clip in data[groupe].values():
            if not (ROOT / clip["origine"]).is_file():
                raise ValueError(f"Son absent : {clip['origine']}")
    tmp = CHOIX.with_suffix(".tmp")
    tmp.write_text(nom, encoding="utf8")
    tmp.replace(CHOIX)


def choisir():
    import tkinter as tk
    from tkinter import messagebox, ttk
    import sons

    f = tk.Tk()
    f.title("Alphaggie • Choisir la voix")
    f.resizable(False, False)
    cadre = ttk.Frame(f, padding=22)
    cadre.pack()
    ttk.Label(cadre, text="Quelle voix utiliser ?", font=("Segoe UI", 15, "bold")).pack(anchor="w")
    try:
        active = index().parent.name
    except ValueError:
        active = "originale"
    choix = tk.StringVar(value=active)
    for nom, titre in NOMS.items():
        ttk.Radiobutton(cadre, text=titre, variable=choix, value=nom).pack(anchor="w", pady=6)
    ttk.Label(cadre, text="Le choix s’applique au prochain lancement du jeu et de l’éditeur.").pack(pady=8)

    def valider():
        try:
            sons.charger(index(choix.get()))
            activer(choix.get())
        except (OSError, ValueError) as erreur:
            messagebox.showerror("Voix indisponible", str(erreur))
            return
        f.destroy()

    ttk.Button(cadre, text="Enregistrer", command=valider).pack(anchor="e")
    f.bind("<Return>", lambda e: valider())
    f.bind("<Escape>", lambda e: f.destroy())
    f.mainloop()


if __name__ == "__main__":
    choisir()
