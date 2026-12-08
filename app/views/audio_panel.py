"""Sous-onglets « Effets sonores » et « Musiques » : tableau de sons avec lecteurs et remplacement.
SFX and Music sub-tabs: a table of sounds with players and a replace button.

Colonnes : Description (icône + nom) | Ressource d'origine (lecteur) | Ressource modifiée (lecteur) | Action.
"""
from __future__ import annotations

import sys
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

from PIL import Image, ImageTk

from app.app_paths import resource_path
from app.controllers.create_mod_controller import CreateModController
from app.language_manager import LanguageManager
from app.models.audio import PreviewPlayer, default_backend, format_time
from app.models.resource_table import Resource, get_resources
from app.views.audio_layout import AudioEntry, build_audio_entries, missing_texts
from app.views.widgets import IconButton, ScrollableFrame

ICON_SIZE = 24          # taille de l'icône de l'entité qui émet le son
INDENT = 18             # décalage vers la droite par niveau d'imbrication
SEPARATOR_COLOR = "#9aa3ad"
PLAYING_ICON = {"playing": "pause", "finished": "refresh"}  # icône du bouton selon l'état (sinon : lecture)
PREFETCH_BATCH = 12     # lignes préparées par « tour » d'arrière-plan à l'ouverture de l'onglet
DESCRIPTION_WRAP = 270  # largeur (pixels) à partir de laquelle une description passe à la ligne
PLAYER_COLUMN = 262     # largeur minimale des colonnes « origine » et « modifiée »
ACTION_COLUMN = 120
HINT_KEYS = {"sfx": "sfx_panel.hint", "bgm": "audio_panel.hint_bgm"}


@dataclass
class _Control:
    """Un lecteur (celui de la colonne « origine » ou « modifiée » d'une ligne). / One player."""

    player: PreviewPlayer
    play_button: IconButton
    scale: ttk.Scale
    time_label: ttk.Label
    loaded: bool = False        # le son a-t-il été chargé dans le lecteur ?
    dragging: bool = False      # l'utilisateur déplace le curseur de lecture


@dataclass
class _Row:
    """Les widgets d'UNE ligne (un son). / Widgets of ONE row (one sound)."""

    resource: Resource
    original: _Control
    modified: _Control
    modified_player: tk.Frame   # lecteur de la colonne « modifiée » (affiché seulement s'il y a un fichier)
    file_frame: tk.Frame        # nom du fichier choisi + poubelle
    file_label: ttk.Label
    trash: IconButton
    placeholder: ttk.Label      # « — » tant qu'aucun fichier n'est choisi
    upload: ttk.Button
    source: object = None       # FileSource de remplacement actuellement pris en compte (ou None)


class AudioPanel(ttk.Frame):
    """Contenu d'un sous-onglet de sons (« sfx » ou « bgm »). Vue passive : l'état est dans le contrôleur.

    La liste (jusqu'à ~250 lignes) est construite UNE fois, à la première ouverture du sous-onglet, puis
    seulement mise à jour ligne par ligne : la reconstruire entièrement à chaque action serait trop lent.
    Les sons ne sont pas gardés en mémoire (on ne lit que leur en-tête pour la durée) : une musique de
    plusieurs minutes n'est lue qu'au moment où on l'écoute.
    """

    def __init__(self, parent: tk.Misc, controller: CreateModController, lang: LanguageManager, category: str) -> None:
        super().__init__(parent, padding=(0, 6, 0, 0))
        self._controller = controller
        self._lang = lang
        self._category = category              # "sfx" ou "bgm"
        self._rows: dict = {}                  # ResourceId → _Row
        self._built = False
        self._current: _Control | None = None  # le lecteur en cours de lecture (un seul à la fois)
        self._tick_job: str | None = None
        self._photos: dict[str, ImageTk.PhotoImage | None] = {}   # cache des icônes (références gardées !)
        self._bold = tkfont.nametofont("TkDefaultFont").copy()
        self._bold.configure(weight="bold")
        self._background = ttk.Style().lookup("TFrame", "background") or "#f0f0f0"
        self._backend = default_backend()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        ttk.Label(self, text=lang.t(HINT_KEYS.get(category, "sfx_panel.hint")), foreground="#666666").grid(
            row=0, column=0, sticky="w", pady=(0, 4))
        self._list = ScrollableFrame(self, orient="vertical", height=64)
        self._list.grid(row=1, column=0, sticky="nsew")
        grid = self._list.inner
        # L'espace en plus est réparti entre les trois colonnes de contenu (2 : 1 : 1) pour qu'elles restent équilibrées.
        grid.columnconfigure(0, weight=2, minsize=240)
        grid.columnconfigure(1, weight=1, minsize=PLAYER_COLUMN)
        grid.columnconfigure(2, weight=1, minsize=PLAYER_COLUMN)
        grid.columnconfigure(3, minsize=ACTION_COLUMN)
        self.bind("<Map>", lambda _e: self.ensure_built(), add="+")     # construit à la première ouverture
        self.bind("<Unmap>", lambda _e: self._stop_current(), add="+")  # on quitte le sous-onglet : silence
        self.bind("<Destroy>", self._on_destroy, add="+")

    # ------------------------------------------------------------------ construction

    def ensure_built(self) -> None:
        """Construit le tableau si ce n'est pas déjà fait. / Build the table once."""
        if self._built:
            return
        self._built = True
        table = get_resources()
        entries = build_audio_entries(self._lang, table, self._category)
        self._report_missing_texts(table)
        grid = self._list.inner
        if not entries:
            ttk.Label(grid, text=self._lang.t("sfx_panel.empty"), foreground="#666666").grid(
                row=0, column=0, columnspan=4, sticky="w", padx=8, pady=8)
            return
        self._column_headers()
        row_index, last_was_separator = 1, True   # pas de trait juste sous la ligne des titres de colonnes
        for entry in entries:
            if entry.kind == "group_start":
                if not last_was_separator:
                    self._separator(row_index)
                    row_index += 1
                self._group_header(row_index, entry)
                row_index, last_was_separator = row_index + 1, False
            elif entry.kind == "group_end":
                if not last_was_separator:
                    self._separator(row_index)
                    row_index += 1
                last_was_separator = True
            else:
                self._sound_row(row_index, entry)
                row_index, last_was_separator = row_index + 1, False
        self._prefetch(list(self._rows.values()))

    def _report_missing_texts(self, table) -> None:
        """Écrit dans la console les textes qui manquent (et font masquer des sons) : aide pour compléter la langue."""
        missing = missing_texts(self._lang, table, self._category)
        if missing:
            shown = ", ".join(missing[:40]) + (f" … (+{len(missing) - 40})" if len(missing) > 40 else "")
            print(f"[{self._category}] {len(missing)} texte(s) manquant(s) dans la langue « {self._lang.language} » : "
                  f"{shown}", file=sys.stderr)

    def _column_headers(self) -> None:
        """Titres des colonnes (la colonne « Action » n'a pas de titre : son bouton est explicite)."""
        t, grid = self._lang.t, self._list.inner
        for column, key in ((0, "col_description"), (1, "col_original"), (2, "col_modified")):
            tk.Label(grid, text=t("audio_panel." + key), font=self._bold, background=self._background, anchor="w").grid(
                row=0, column=column, sticky="w", padx=(12 if column == 0 else 4, 4), pady=(2, 4))

    def _separator(self, row: int) -> None:
        """Ligne de démarcation d'une section. / Section divider line."""
        tk.Frame(self._list.inner, height=1, background=SEPARATOR_COLOR).grid(
            row=row, column=0, columnspan=4, sticky="ew", pady=(6, 4))

    def _icon(self, relative_path: str | None) -> ImageTk.PhotoImage | None:
        """Icône d'une entité (fichier .ico/.png de assets/icons) ; None si absente ou illisible (jamais bloquant)."""
        if not relative_path:
            return None
        if relative_path not in self._photos:
            try:
                image = Image.open(resource_path(relative_path)).convert("RGBA")
                self._photos[relative_path] = ImageTk.PhotoImage(image.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS))
            except (OSError, ValueError):
                self._photos[relative_path] = None
        return self._photos[relative_path]

    def _icon_holder(self, parent: tk.Misc, relative_path: str | None) -> tk.Frame:
        """Case de taille fixe contenant l'icône (vide s'il n'y en a pas) : garde les textes alignés."""
        holder = tk.Frame(parent, width=ICON_SIZE + 6, height=ICON_SIZE + 2, background=self._background)
        holder.pack_propagate(False)
        photo = self._icon(relative_path)
        if photo is not None:
            tk.Label(holder, image=photo, background=self._background, borderwidth=0).pack(expand=True)
        return holder

    def _group_header(self, row: int, entry: AudioEntry) -> None:
        """Titre d'un groupe : icône + nom en gras, décalé selon la profondeur."""
        frame = tk.Frame(self._list.inner, background=self._background)
        frame.grid(row=row, column=0, columnspan=4, sticky="w", padx=(8 + entry.depth * INDENT, 4), pady=(0, 2))
        self._icon_holder(frame, entry.icon).pack(side="left")
        tk.Label(frame, text=entry.text, font=self._bold, background=self._background).pack(side="left", padx=(2, 0))

    def _make_control(self, parent: tk.Misc) -> _Control:
        """Un lecteur : bouton lecture/pause, curseur de position, temps « courant / durée »."""
        t = self._lang.t
        play_button = IconButton(parent, "play", lambda: None, tooltip=t("player.play"), size=20, background=self._background)
        play_button.pack(side="left")
        scale = ttk.Scale(parent, from_=0, to=1, orient="horizontal", length=100)
        scale.pack(side="left", padx=4)
        time_label = ttk.Label(parent, text="—", width=15, anchor="w")
        time_label.pack(side="left")
        control = _Control(PreviewPlayer(self._backend), play_button, scale, time_label)
        play_button._command = lambda c=control: self._toggle(c)
        scale.bind("<ButtonPress-1>", lambda _e, c=control: setattr(c, "dragging", True), add="+")
        scale.bind("<B1-Motion>", lambda _e, c=control: self._preview_drag(c), add="+")
        scale.bind("<ButtonRelease-1>", lambda _e, c=control: self._seek_released(c), add="+")
        return control

    def _sound_row(self, row: int, entry: AudioEntry) -> None:
        """Une ligne : [icône + description] [lecteur d'origine] [lecteur modifié + fichier] [bouton]."""
        t = self._lang.t
        grid, resource = self._list.inner, entry.resource
        indent = 8 + (entry.depth + 1) * INDENT          # un son est décalé sous le titre de son groupe

        left = tk.Frame(grid, background=self._background)
        left.grid(row=row, column=0, sticky="ew", padx=(indent, 4), pady=2)
        self._icon_holder(left, entry.icon).pack(side="left")
        tk.Label(left, text=entry.text, background=self._background, anchor="w", justify="left",
                 wraplength=DESCRIPTION_WRAP).pack(side="left", padx=(2, 0))

        original_frame = tk.Frame(grid, background=self._background)
        original_frame.grid(row=row, column=1, sticky="w", padx=4)
        original = self._make_control(original_frame)

        modified_cell = tk.Frame(grid, background=self._background)
        modified_cell.grid(row=row, column=2, sticky="w", padx=4)
        placeholder = ttk.Label(modified_cell, text="—", foreground="#999999")
        modified_player = tk.Frame(modified_cell, background=self._background)
        modified = self._make_control(modified_player)
        file_frame = tk.Frame(modified_cell, background=self._background)
        file_label = ttk.Label(file_frame, text="", foreground="#1a5fb4")
        file_label.pack(side="left")
        trash = IconButton(file_frame, "trash", lambda: None, tooltip=t("sfx_panel.remove"), hover_color="#c62828",
                           size=16, background=self._background)
        trash.pack(side="left", padx=(4, 0))

        upload = ttk.Button(grid, text=t("sfx_panel.replace"), width=-12)
        upload.grid(row=row, column=3, sticky="e", padx=(4, 8))

        item = _Row(resource, original, modified, modified_player, file_frame, file_label, trash, placeholder, upload)
        self._rows[resource.id] = item
        trash._command = lambda r=item: self._remove_replacement(r)
        upload.configure(command=lambda r=item: self._choose_file(r))
        self._paint_source(item)

    # ------------------------------------------------------------------ état d'une ligne

    def refresh(self) -> None:
        """Remet les lignes à jour d'après le contrôleur (nouveau mod, modification, remise à zéro…)."""
        if not self._built:
            return
        self._stop_current()
        for item in self._rows.values():
            if self._controller.resource_file(item.resource.id) != item.source:
                item.modified.loaded = False
            self._paint_source(item)
        self._prefetch([r for r in self._rows.values() if not (r.original.loaded and r.modified.loaded)])

    def _paint_source(self, item: _Row) -> None:
        """Affiche (ou cache) le lecteur du fichier de remplacement, son nom et le bon texte du bouton."""
        t = self._lang.t
        source = self._controller.resource_file(item.resource.id)
        item.source = source
        for widget in (item.placeholder, item.modified_player, item.file_frame):
            widget.pack_forget()
        if source is None:
            item.placeholder.pack(anchor="w")
            item.upload.configure(text=t("sfx_panel.replace"))
        else:
            name = source.name
            item.file_label.configure(text=name if len(name) <= 36 else name[:33] + "…")
            item.modified_player.pack(anchor="w")
            item.file_frame.pack(anchor="w")
            item.upload.configure(text=t("sfx_panel.change"))

    def _load_original(self, item: _Row) -> None:
        item.original.loaded = True
        item.original.player.load(self._controller.original_audio(item.resource))
        self._after_load(item.original)

    def _load_modified(self, item: _Row) -> None:
        item.modified.loaded = True
        item.modified.player.load(self._controller.replacement_audio(item.resource))
        self._after_load(item.modified)

    def _after_load(self, control: _Control) -> None:
        control.scale.configure(to=max(control.player.duration, 0.001))
        control.scale.set(0)
        self._paint(control)

    def _prefetch(self, items: list[_Row]) -> None:
        """Prépare les lignes par petits lots, sans figer l'interface (les durées apparaissent peu à peu)."""
        batch, rest = items[:PREFETCH_BATCH], items[PREFETCH_BATCH:]
        for item in batch:
            if not item.original.loaded:
                self._load_original(item)
            if item.source is not None and not item.modified.loaded:
                self._load_modified(item)
        if rest:
            self.after(5, lambda: self._prefetch(rest) if self.winfo_exists() else None)

    def _paint(self, control: _Control) -> None:
        """Icône du bouton, position du curseur et temps affiché, selon l'état du lecteur."""
        t, player = self._lang.t, control.player
        if player.state == "unavailable":
            control.play_button.set_icon("play", t("player.unavailable"))
            control.scale.state(["disabled"])
            control.time_label.configure(text="—")
            return
        control.scale.state(["!disabled"])
        icon = PLAYING_ICON.get(player.state, "play")
        tip = {"playing": t("player.pause"), "finished": t("player.replay")}.get(player.state, t("player.play"))
        control.play_button.set_icon(icon, tip)
        if not control.dragging:
            control.scale.set(player.position)
        control.time_label.configure(text=f"{format_time(player.position)} / {format_time(player.duration)}")

    # ------------------------------------------------------------------ lecture

    def _toggle(self, control: _Control) -> None:
        if control.player.state == "unavailable":
            return
        if self._current is not None and self._current is not control:
            self._stop_current()                      # un seul son à la fois
        control.player.toggle()
        if control.player.state == "playing":
            self._current = control
            self._schedule_tick()
        self._paint(control)

    def _stop_current(self) -> None:
        control, self._current = self._current, None
        if control is not None:
            control.player.stop()
            if control.player.state != "unavailable":
                self._paint(control)
        elif self._built:
            self._backend.stop()

    def _schedule_tick(self) -> None:
        if self._tick_job is None:
            self._tick_job = self.after(50, self._tick)

    def _tick(self) -> None:
        """Met à jour le temps pendant la lecture et détecte la fin du son."""
        self._tick_job = None
        control = self._current
        if control is None:
            return
        state = control.player.update()
        self._paint(control)
        if state == "playing":
            self._schedule_tick()

    def _preview_drag(self, control: _Control) -> None:
        """Pendant le glissement du curseur : affiche le temps visé sans jouer."""
        control.time_label.configure(text=f"{format_time(control.scale.get())} / {format_time(control.player.duration)}")

    def _seek_released(self, control: _Control) -> None:
        """Curseur relâché : se placer à cet instant (la lecture continue si elle était en cours)."""
        control.dragging = False
        if control.player.state == "unavailable":
            return
        if self._current is not None and self._current is not control and control.player.state == "playing":
            self._stop_current()
        control.player.seek(control.scale.get())
        if control.player.state == "playing":
            self._current = control
            self._schedule_tick()
        self._paint(control)

    # ------------------------------------------------------------------ remplacement

    def _choose_file(self, item: _Row) -> None:
        t = self._lang.t
        file_text = filedialog.askopenfilename(
            parent=self, title=t("sfx_panel.dialog"),
            filetypes=[(t("create_mod.files_of_type", type="WAV"), "*.wav"), (t("create_mod.all_files"), "*.*")])
        if not file_text:  # annulé
            return
        error = self._controller.set_resource_file(item.resource.id, file_text)
        if error:
            messagebox.showerror(t("common.error"), error, parent=self)
            return
        self._after_file_change(item)

    def _remove_replacement(self, item: _Row) -> None:
        self._controller.remove_resource(item.resource.id)
        self._after_file_change(item)

    def _after_file_change(self, item: _Row) -> None:
        if self._current is item.modified:
            self._stop_current()
        self._paint_source(item)
        if item.source is not None:
            self._load_modified(item)  # on peut écouter tout de suite le nouveau fichier

    # ------------------------------------------------------------------ fin de vie

    def _on_destroy(self, _event: tk.Event) -> None:
        if self._tick_job is not None:
            try:
                self.after_cancel(self._tick_job)
            except tk.TclError:
                pass
        self._backend.stop()