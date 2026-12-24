import unittest
import banques
import tempfile
from pathlib import Path
import wave
import io
import sons
import detecter
import editeur
from types import SimpleNamespace
from unittest.mock import patch

import jeu


class Tests(unittest.TestCase):
    def test_sons(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(banques, "CHOIX", Path(tmp)/"choix.txt"):
            self.assertEqual(banques.index().parent.name, "originale")
            for nom in ("marin", "originale"):
                banques.activer(nom)
                self.assertEqual(banques.index().parent.name, nom)
                self.verifier_sons(sons.charger())

    def verifier_sons(self, data):
        self.assertEqual(list(data["lettres"]), list(jeu.ascii_uppercase))
        for groupe in data.values():
            for clip in groupe.values():
                with wave.open(io.BytesIO(sons.extrait(clip))) as f:
                    self.assertEqual(f.getnframes(), clip["fin"] - clip["debut"])
                    self.assertTrue(any(f.readframes(f.getnframes())))

    @patch("sons.jouer")
    @patch("sons.sauver")
    def test_editeur(self, sauver, jouer):
        f = jeu.tk.Tk()
        f.withdraw()
        j = editeur.Editeur(f)
        self.addCleanup(j.fermer)
        cible = j.index
        for i in range(len(j.clips)):
            j.ouvrir(i)
            a = j.clip["debut"]
            j.pas(1, True)
            self.assertEqual(j.clip["debut"], a+1)
            j.annuler()
            self.assertEqual(j.clip["debut"], a)
        sauver.assert_called_with(j.data, cible)

    def test_detection(self):
        data = detecter.analyser()
        self.assertEqual([len(g) for g in data.values()], [26, 5, 6])
        for groupe in data.values():
            fin = 0
            for clip in groupe.values():
                self.assertGreaterEqual(clip["debut"], fin)
                fin = clip["fin"]

    def test_filtre(self):
        for code in (0x5B, 0x5C, 0x5D, 0x12, 0x09, 0x31):
            self.assertFalse(jeu.clavier.autorisee(code))
        for code in (0x1B, 0x20, 0x7A, *range(65, 91)):
            self.assertTrue(jeu.clavier.autorisee(code))

    @patch("jeu.mixer")
    def test_partie(self, lecture):
        f = jeu.tk.Tk()
        f.withdraw()
        canal = lecture.Channel.return_value
        canal.get_busy.return_value = False
        j = jeu.Jeu(f, *jeu.configuration())
        self.addCleanup(j.fermer)

        def attendre():
            fin = jeu.tk.BooleanVar()
            def verifier():
                if j.libre:
                    fin.set(True)
                else:
                    f.after(10, verifier)
            f.after(1, verifier)
            limite = f.after(3000, lambda: fin.set(False))
            f.wait_variable(fin)
            f.after_cancel(limite)
            self.assertTrue(fin.get())

        attendre()
        cible = j.cible
        self.assertEqual(len(j.c.find_all()), 1)
        self.assertEqual(j.c.itemcget(j.c.find_all()[0], "text"), cible)
        j.touche(SimpleNamespace(keycode=49, keysym="1", char="1"))
        attendre()
        self.assertEqual(j.etat, "encore")
        self.assertEqual(j.cible, cible)
        j.repeter()
        attendre()
        touche = SimpleNamespace(keycode=ord(cible), keysym=cible, char=cible.lower())
        j.touche(touche)
        self.assertEqual(j.etat, "bravo")
        attendre()
        j.touche(touche)
        self.assertTrue(j.libre)
        self.assertEqual(canal.play.call_count, 5)

        canal.get_busy.return_value = True
        j.pressees.clear()
        j.touche(SimpleNamespace(keycode=50, keysym="2", char="2"))
        j.touche(SimpleNamespace(keycode=51, keysym="3", char="3"))
        self.assertEqual(canal.play.call_count, 6)
        self.assertFalse(j.libre)
        self.assertEqual(j.etat, "encore")
        ancienne_attente = j.rappel
        j.touche(SimpleNamespace(keycode=ord(j.cible), keysym=j.cible, char=j.cible))
        self.assertEqual(j.etat, "bravo")
        self.assertNotIn(ancienne_attente, f.tk.call("after", "info"))
        j.touche(SimpleNamespace(keycode=52, keysym="4", char="4"))
        self.assertEqual(canal.play.call_count, 7)
        canal.get_busy.return_value = False
        attendre()
        self.assertEqual(canal.play.call_count, 8)
        canal.get_busy.return_value = True
        j.pressees.clear()
        j.suivante()
        self.assertFalse(j.libre)
        j.touche(SimpleNamespace(keycode=53, keysym="5", char="5"))
        self.assertEqual(canal.play.call_count, 9)
        j.touche(SimpleNamespace(keycode=ord(j.cible), keysym=j.cible, char=j.cible))
        self.assertEqual(j.etat, "bravo")
        self.assertEqual(canal.play.call_count, 10)

    @patch("clavier.user")
    def test_focus(self, user):
        import ctypes
        from unittest.mock import Mock
        filtre = jeu.clavier.Filtre(Mock())
        user.GetAncestor.return_value = user.GetForegroundWindow.return_value = 10
        user.SetWindowsHookExW.return_value = 42
        filtre.activer(None)
        touche = ctypes.wintypes.DWORD(0x5B)
        adresse = ctypes.addressof(touche)
        self.assertEqual(filtre.filtrer(0, 0x100, adresse), 1)
        user.GetForegroundWindow.return_value = 11
        filtre.filtrer(0, 0x100, adresse)
        user.CallNextHookEx.assert_called_once()
        filtre.liberer()
        user.UnhookWindowsHookEx.assert_called_once_with(42)