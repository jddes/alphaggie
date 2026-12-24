"""Tests hors ligne du studio, avec des trames silencieuses."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

try:
    import audition as a
except ModuleNotFoundError as e:
    if not e.name.startswith("openai"):
        raise
    raise unittest.SkipTest("Utiliser .venv-voix pour le studio") from e


class Tests(unittest.TestCase):
    @patch("audition.messagebox.askokcancel", return_value=True)
    @patch("audition.winsound.PlaySound")
    @patch.dict(os.environ, OPENAI_API_KEY="test")
    def test_studio(self, jouer, accord):
        with tempfile.TemporaryDirectory() as tmp, patch.object(a, "DOSSIER", Path(tmp)):
            f = a.tk.Tk()
            f.withdraw()
            j = a.Atelier(f)
            self.addCleanup(j.fermer)
            j.cocher(False)
            for nom in ("marin", "coral"):
                j.selection[nom].set(True)
            with patch("audition.voix.produire", return_value=bytes(4800)) as api:
                j.lancer()
                for _ in range(2):
                    j.travail.result(timeout=3)
                    j.verifier()
                self.assertEqual(len(j.prises), 2)
                j.lancer()
                self.assertEqual(api.call_count, 2)
                self.assertEqual(accord.call_count, 1)
            for ident in j.table.get_children():
                j.table.selection_set(ident)
                j.ecouter()
                self.assertIn(ident, jouer.call_args.args[0])
                with wave.open(jouer.call_args.args[0]) as fichier:
                    self.assertEqual(fichier.getframerate(), 24000)
            j.favori()
            j.filtre.set(True)
            j.afficher()
            self.assertEqual(len(j.table.get_children()), 1)
            self.assertTrue(dict(a.historique())[ident]["favori"])
            j.table.selection_set(ident)
            j.texte.delete("1.0", "end")
            j.reprendre()
            self.assertEqual(j.texte.get("1.0", "end-1c"), "B, comme bébé !")
