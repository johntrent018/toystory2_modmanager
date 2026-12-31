"""Onglet « Paramètres ». / Settings tab."""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app.controllers.settings_controller import PathChoice, SettingsController
from app.event_bus import EventBus, Events
from app.language_manager import LanguageManager
from app.views.exe_info import flag_image, recognized_text
from app.views.widgets import IconButton

GREEN = "#2e7d32"
RED = "#c62828"
FLAG_HEIGHT = 14   # hauteur des drapeaux dans la liste des dossiers


class SettingsTab(ttk.Frame):
    """Choix du dossier d'installation du jeu. / Game installation folder selection.

    Vue "passive" : aucune règle métier ici, tout passe par le contrôleur.
    """

    def __init__(self, parent: tk.Misc, controller: SettingsController, lang: LanguageManager, bus: EventBus) -> None:
        super().__init__(parent, padding=12)
        self._controller = controller
        self._lang = lang
        self._choices: list[PathChoice] = []  # chemins proposés dans la liste déroulante (favoris puis récents)
        self._menu_images: list[tk.PhotoImage] = []  # drapeaux du menu (références gardées, sinon Tkinter les perd)
        self._blank_flag: tk.PhotoImage | None = None  # espace transparent de la taille d'un drapeau (garde les textes alignés)
        self._language_codes: list[str] = []
        self._build_ui()
        bus.subscribe(Events.GAME_PATH_CHANGED, self._on_game_path_changed, owner=self)
        self._refresh()

    def _build_ui(self) -> None:
        t = self._lang.t

        # --- Dossier du jeu
        game = ttk.LabelFrame(self, text=t("settings.game_path.title"), padding=12)
        game.pack(fill="x", pady=(0, 12))
        game.columnconfigure(0, weight=1)
        ttk.Label(game, text=t("settings.game_path.help"), wraplength=800, justify="left").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        
        # Liste déroulante : un bouton affichant le dossier actuel (drapeau + chemin), qui ouvre la liste des favoris (★) puis des
        # récents. Chaque ligne a le drapeau de son jeu ; choisir une ligne change de dossier de jeu tout de suite.
        self._path_button = ttk.Menubutton(game, direction="below", compound="left")
        self._path_button.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        self._path_menu = tk.Menu(self._path_button, tearoff=False)
        self._path_button.configure(menu=self._path_menu)
        ttk.Button(game, text=t("common.browse"), command=self._on_browse).grid(row=1, column=1, padx=(0, 8))

        # Étoile des favoris : creuse = pas favori, pleine (dorée) = favori ; un clic bascule.
        self._favorite_button = IconButton(game, "star", self._on_favorite_clicked, color="#777777", hover_color="#e0a100", size=24)
        self._favorite_button.grid(row=1, column=2)
        self._status = ttk.Label(game)
        self._status.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))

        # Édition (langue) de toy2.exe : drapeau + phrase, affichés seulement si elle est reconnue.
        self._exe_flag: object = None  # référence à l'image du drapeau (sinon Tkinter la perd)
        self._exe_label = ttk.Label(game, compound="left")
        self._exe_label.grid(row=3, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self._exe_label.grid_remove()

        # --- Langue préférée
        language = ttk.LabelFrame(self, text=t("settings.language.title"), padding=12)
        language.pack(fill="x", pady=(0, 12))
        language.columnconfigure(0, weight=1)
        ttk.Label(language, text=t("settings.language.help"), wraplength=800, justify="left").grid(
            row=0, column=0, sticky="w", pady=(0, 8))
        choices = self._controller.language_choices()
        self._language_codes = [code for code, _ in choices]
        self._language_combo = ttk.Combobox(language, state="readonly", values=[name for _, name in choices], width=30)
        self._language_combo.grid(row=1, column=0, sticky="w")
        preferred = self._controller.preferred_language()
        if preferred in self._language_codes:
            self._language_combo.current(self._language_codes.index(preferred))
        self._language_combo.bind("<<ComboboxSelected>>", self._on_language_selected)

    def _on_language_selected(self, _event: tk.Event) -> None:
        """Appliqué tout de suite : la fenêtre principale reconstruit l'interface dans la nouvelle langue."""
        index = self._language_combo.current()
        if 0 <= index < len(self._language_codes):
            self._controller.set_preferred_language(self._language_codes[index])

    def _on_browse(self) -> None:
        current = self._controller.game_path_text()
        initial = current if current and Path(current).is_dir() else str(Path.home())
        folder = filedialog.askdirectory(parent=self, title=self._lang.t("settings.game_path.dialog_title"),
                                         initialdir=initial, mustexist=True)
        if not folder:  # boîte de dialogue annulée
            return
        error = self._controller.set_game_path(folder)
        if error:
            messagebox.showerror(self._lang.t("common.error"), error, parent=self)

    def _on_game_path_changed(self, **_: object) -> None:
        self._refresh()

    def _flag_or_blank(self, edition: str | None) -> tk.PhotoImage:
        """Le drapeau de cette édition, ou un espace transparent de même taille (édition inconnue, dossier introuvable)."""
        flag = flag_image(edition, FLAG_HEIGHT) if edition else None
        if flag is not None:
            return flag
        if self._blank_flag is None:
            reference = flag_image("fr_FR", FLAG_HEIGHT)
            self._blank_flag = tk.PhotoImage(width=reference.width() if reference else 20, height=FLAG_HEIGHT)
        return self._blank_flag

    def _choice_label(self, choice: PathChoice) -> str:
        """Texte d'une ligne de la liste : ★ si favori, le chemin, puis « dossier introuvable » s'il n'existe plus."""
        star = "★ " if choice.favorite else ""
        missing = f"  ({self._lang.t('settings.game_path.missing')})" if not choice.exists else ""
        return f"{star}{choice.text}{missing}"

    def _on_path_chosen(self, index: int) -> None:
        """Une ligne de la liste a été choisie : on utilise ce dossier (ou on propose de l'oublier s'il n'existe plus)."""
        t = self._lang.t
        if 0 <= index < len(self._choices):
            choice = self._choices[index]
            if not choice.exists:
                if messagebox.askyesno(t("common.error"), t("settings.game_path.forget_question", path=choice.text), parent=self):
                    self._controller.forget_path(choice.text)
            elif self._controller.current_choice_index([choice]) != 0:  # déjà le dossier actuel : rien à faire
                error = self._controller.set_game_path(choice.text)
                if error:
                    messagebox.showerror(t("common.error"), error, parent=self)
        self._refresh()

    def _on_favorite_clicked(self) -> None:
        self._controller.toggle_current_favorite()
        self._refresh()

    def _refresh(self) -> None:
        """Affiche la liste des chemins, le chemin actuel, son état (valide ou non) et l'édition reconnue de l'exécutable.
        Show the paths list, the current path, its status and the recognised edition of the executable.
        """
        t = self._lang.t
        valid = self._controller.is_game_path_valid()
        code = self._controller.game_exe_language() if valid else None

        # La liste : une ligne par chemin, avec le drapeau de son jeu à gauche.
        self._choices = self._controller.path_choices()
        self._path_menu.delete(0, "end")
        self._menu_images = []
        for index, choice in enumerate(self._choices):
            image = self._flag_or_blank(choice.edition)
            self._menu_images.append(image)
            self._path_menu.add_command(label=self._choice_label(choice), image=image, compound="left",
                                        command=lambda i=index: self._on_path_chosen(i))
        # Le bouton montre le dossier actuel (avec son drapeau).
        current = self._controller.game_path_text()
        index = self._controller.current_choice_index(self._choices)
        text = self._choice_label(self._choices[index]) if index >= 0 else current
        self._path_button.configure(text=text or "—", image=self._flag_or_blank(code))
        # L'étoile n'a de sens que pour un dossier de jeu valide.
        if valid:
            favorite = self._controller.is_current_favorite()
            self._favorite_button.set_icon("star_filled" if favorite else "star",
                                           t("settings.game_path.favorite_remove" if favorite else "settings.game_path.favorite_add"))
            self._favorite_button.grid()
        else:
            self._favorite_button.grid_remove()
        if valid:
            self._status.configure(text=t("settings.game_path.status_valid"), foreground=GREEN)
        else:
            self._status.configure(text=t("settings.game_path.status_invalid"), foreground=RED)
        if code is None:
            self._exe_flag = None
            self._exe_label.grid_remove()       # édition non reconnue : rien à afficher ici
        else:
            self._exe_flag = flag_image(code)   # None si le drapeau est introuvable : on affiche alors le texte seul
            text = recognized_text(self._lang, code)
            self._exe_label.configure(text=" " + text if self._exe_flag else text, image=self._exe_flag or "")
            self._exe_label.grid()