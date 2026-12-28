"""Sous-onglet « Textes » des ressources modifiées. / "Texts" sub-tab of the modified resources.

Les textes du jeu sont des octets de toy2.exe dont la position dépend de l'édition (langue) de l'exécutable :
sans édition reconnue, on ne peut pas proposer de les modifier.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from app.controllers.create_mod_controller import CreateModController
from app.language_manager import LanguageManager
from app.views.exe_info import flag_image, recognized_text


class TextsPanel(ttk.Frame):
    """Affiche l'état de la reconnaissance de l'exécutable (et, plus tard, la liste des textes modifiables)."""

    def __init__(self, parent: tk.Misc, controller: CreateModController, lang: LanguageManager) -> None:
        super().__init__(parent, padding=12)
        self._controller = controller
        self._lang = lang
        self._flag: object = None  # référence à l'image du drapeau (sinon Tkinter la perd)
        self._status = ttk.Label(self, compound="left", justify="left", wraplength=720)
        self._status.pack(anchor="w")
        self._soon = ttk.Label(self, text=lang.t("create_mod.coming_soon"), foreground="#777777")
        self.refresh()

    def refresh(self) -> None:
        """Met l'affichage à jour d'après la langue de l'exécutable (appelé quand le dossier du jeu change)."""
        code = self._controller.game_exe_language()
        if code is None:
            self._flag = None
            self._status.configure(text=self._lang.t("create_mod.texts_unrecognized"), image="", foreground="#a15c00")
            self._soon.pack_forget()                 # rien à proposer tant que l'édition n'est pas connue
            return
        self._flag = flag_image(code)
        self._status.configure(text=" " + recognized_text(self._lang, code) if self._flag else recognized_text(self._lang, code),
                               image=self._flag or "", foreground="")
        self._soon.pack(anchor="w", pady=(10, 0))