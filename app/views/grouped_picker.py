"""Liste déroulante à groupes titrés. / Dropdown with titled groups."""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Any

HEADER_COLOR = "#1a5fb4"  # couleur des titres de groupes


class GroupedPicker(ttk.Frame):
    """Bouton déroulant dont le menu contient des GROUPES avec un titre en gras (ex. « Niveaux », « Autres »).

    Pourquoi pas une `ttk.Combobox` ? Une Combobox est une simple liste de textes : on ne peut ni mettre
    un titre en gras ni intercaler des séparateurs. Un `Menubutton` + `Menu` permet les deux : les titres
    sont des entrées désactivées (donc non cliquables) affichées en gras.
    """

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.selected: Any = None  # valeur (identifiant) de l'option choisie, ou None
        ttk.Style().configure("Picker.TMenubutton", anchor="w", padding=(8, 3))
        self._button = ttk.Menubutton(self, style="Picker.TMenubutton", direction="below")
        self._button.pack(fill="x")
        self._menu = tk.Menu(self._button, tearoff=False, disabledforeground=HEADER_COLOR)
        self._button["menu"] = self._menu
        self._bold = tkfont.nametofont("TkDefaultFont").copy()  # garder la référence (sinon la police disparaît)
        self._bold.configure(weight="bold")

    def set_options(self, groups: list[tuple[str | None, list[tuple[Any, str]]]], placeholder: str) -> None:
        """Remplace les options : [(titre ou None, [(valeur, libellé), …]), …].
        Sélectionne la première option ; s'il n'y en a aucune, affiche `placeholder` et se désactive.
        """
        self._menu.delete(0, "end")
        first: tuple[Any, str] | None = None
        shown_groups = 0
        for title, items in groups:
            if not items:
                continue  # un groupe vide n'est pas affiché
            if shown_groups:
                self._menu.add_separator()
            shown_groups += 1
            if title:
                self._menu.add_command(label=title, state="disabled", font=self._bold)  # titre en gras, non cliquable
            for value, label in items:
                first = first or (value, label)
                # lambda avec valeurs par défaut : fige value/label de CE tour de boucle
                self._menu.add_command(label=("    " if title else "") + label,
                                       command=lambda v=value, l=label: self._choose(v, l))
        if first is None:
            self.selected = None
            self._button.configure(text=placeholder)
            self._button.state(["disabled"])
        else:
            self._button.state(["!disabled"])
            self._choose(*first)

    def _choose(self, value: Any, label: str) -> None:
        self.selected = value
        self._button.configure(text=label)