"""Filtre Windows actif uniquement au premier plan pendant le jeu."""
import ctypes as ct
from ctypes import wintypes as wt

user = ct.WinDLL("user32", use_last_error=True)
Retour = ct.c_ssize_t
Procedure = ct.WINFUNCTYPE(Retour, ct.c_int, wt.WPARAM, wt.LPARAM)
user.SetWindowsHookExW.argtypes = [ct.c_int, Procedure, wt.HINSTANCE, wt.DWORD]
user.SetWindowsHookExW.restype = wt.HANDLE
user.UnhookWindowsHookEx.argtypes = [wt.HANDLE]
user.CallNextHookEx.argtypes = [wt.HANDLE, ct.c_int, wt.WPARAM, wt.LPARAM]
user.CallNextHookEx.restype = Retour
user.GetForegroundWindow.restype = wt.HWND
user.GetAncestor.argtypes = [wt.HWND, wt.UINT]
user.GetAncestor.restype = wt.HWND


def autorisee(code):
    # A–Z, Échap, Espace, F11. Laisser les touches de volume accessibles.
    return 0x41 <= code <= 0x5A or code in (0x1B, 0x20, 0x7A, 0xAD, 0xAE, 0xAF)


class Filtre:
    def __init__(self, fenetre):
        self.f = fenetre
        self.hook = None
        self.rappel = Procedure(self.filtrer)
        fenetre.bind("<FocusIn>", self.activer, add="+")
        fenetre.bind("<FocusOut>", self.liberer, add="+")

    def activer(self, event):
        if self.hook:
            return
        self.hwnd = user.GetAncestor(self.f.winfo_id(), 2)  # GA_ROOT
        if self.hwnd and self.hwnd == user.GetForegroundWindow():
            self.hook = user.SetWindowsHookExW(13, self.rappel, None, 0)
            if not self.hook:
                self.f.title("Filtre clavier indisponible")

    def filtrer(self, code, message, adresse):
        # Ne jamais intercepter les relâchements ou les frappes d'une autre fenêtre.
        if (code == 0 and message in (0x100, 0x104)
                and user.GetForegroundWindow() == self.hwnd):
            vk = wt.DWORD.from_address(adresse).value
            if not autorisee(vk):
                return 1
        return user.CallNextHookEx(None, code, message, adresse)

    def liberer(self, event=None):
        if self.hook:
            user.UnhookWindowsHookEx(self.hook)
            self.hook = None
