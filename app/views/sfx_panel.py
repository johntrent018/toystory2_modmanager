"""Sous-onglet « Effets sonores » : liste groupée avec lecteur audio et remplacement par ligne.
SFX sub-tab: grouped list with an audio player and a replace button on each row.
"""
from __future__ import annotations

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
from app.views.sfx_layout import SfxEntry, build_sfx_entries
from app.views.widgets import IconButton, ScrollableFrame

ICON_SIZE = 24          # taille de l'icône de l'entité qui émet le son
INDENT = 18             # décalage vers la droite par niveau d'imbrication
SEPARATOR_COLOR = "#9aa3ad"
PLAYING_ICON = {"playing": "pause", "finished": "refresh"}  # icône du bouton selon l'état (sinon : lecture)
PREFETCH_BATCH = 12     # sons chargés par « tour » d'arrière-plan à l'ouverture de l'onglet


@dataclass
class _Row:
    """Les widgets et le lecteur d'UN son. / Widgets and player of ONE sound."""

    resource: Resource
    player: PreviewPlayer
    play_button: IconButton
    scale: ttk.Scale
    time_label: ttk.Label
    file_label: ttk.Label
    trash: IconButton
    upload: ttk.Button
    source: object = None       # FileSource de remplacement actuellement pris en compte (ou None)
    loaded: bool = False        # le son a-t-il déjà été chargé dans le lecteur ?
    dragging: bool = False      # l'utilisateur est en train de déplacer le curseur de lecture


class SfxPanel(ttk.Frame):
    """Contenu du sous-onglet « Effets sonores ». Vue passive : l'état est dans le contrôleur.

    La liste (jusqu'à ~250 lignes) est construite UNE fois, à la première ouverture du sous-onglet, puis
    seulement mise à jour ligne par ligne : la reconstruire entièrement à chaque action serait trop lent.
    """

    def __init__(self, parent: tk.Misc, controller: CreateModController, lang: LanguageManager, category: str = "sfx") -> None:
        super().__init__(parent, padding=(0, 6, 0, 0))
        self._controller = controller
        self._lang = lang
        self._category = category
        self._rows: dict = {}                  # ResourceId → _Row
        self._built = False
        self._current: _Row | None = None      # la ligne en cours de lecture (une seule à la fois)
        self._tick_job: str | None = None
        self._photos: dict[str, ImageTk.PhotoImage | None] = {}   # cache des icônes (références gardées !)
        self._bold = tkfont.nametofont("TkDefaultFont").copy()
        self._bold.configure(weight="bold")
        self._background = ttk.Style().lookup("TFrame", "background") or "#f0f0f0"
        self._backend = default_backend()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        ttk.Label(self, text=lang.t("sfx_panel.hint"), foreground="#666666").grid(row=0, column=0, sticky="w", pady=(0, 4))
        self._list = ScrollableFrame(self, orient="vertical", height=64)
        self._list.grid(row=1, column=0, sticky="nsew")
        self._list.inner.columnconfigure(0, weight=1)
        self.bind("<Map>", lambda _e: self.ensure_built(), add="+")     # construit à la première ouverture
        self.bind("<Unmap>", lambda _e: self._stop_current(), add="+")  # on quitte le sous-onglet : silence
        self.bind("<Destroy>", self._on_destroy, add="+")

    # ------------------------------------------------------------------ construction

    def ensure_built(self) -> None:
        """Construit la liste si ce n'est pas déjà fait. / Build the list once."""
        if self._built:
            return
        self._built = True
        entries = build_sfx_entries(self._lang, get_resources(), self._category)
        grid = self._list.inner
        if not entries:
            ttk.Label(grid, text=self._lang.t("sfx_panel.empty"), foreground="#666666").grid(
                row=0, column=0, columnspan=4, sticky="w", padx=8, pady=8)
            return
        row_index, last_was_separator = 0, False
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

    def _group_header(self, row: int, entry: SfxEntry) -> None:
        """Titre d'un groupe : icône + nom en gras, décalé selon la profondeur."""
        frame = tk.Frame(self._list.inner, background=self._background)
        frame.grid(row=row, column=0, columnspan=4, sticky="w", padx=(8 + entry.depth * INDENT, 4), pady=(0, 2))
        self._icon_holder(frame, entry.icon).pack(side="left")
        tk.Label(frame, text=entry.text, font=self._bold, background=self._background).pack(side="left", padx=(2, 0))

    def _sound_row(self, row: int, entry: SfxEntry) -> None:
        """Une ligne de son : [icône][nom] [lecteur] [remplacement] [bouton]."""
        t = self._lang.t
        grid, resource = self._list.inner, entry.resource
        indent = 8 + (entry.depth + 1) * INDENT          # un son est décalé sous le titre de son groupe
        left = tk.Frame(grid, background=self._background)
        left.grid(row=row, column=0, sticky="ew", padx=(indent, 4), pady=1)
        self._icon_holder(left, entry.icon).pack(side="left")
        tk.Label(left, text=entry.text, background=self._background, anchor="w", justify="left",
                 wraplength=300).pack(side="left", padx=(2, 0))

        player_frame = tk.Frame(grid, background=self._background)
        player_frame.grid(row=row, column=1, sticky="w", padx=4)
        play_button = IconButton(player_frame, "play", lambda: None, tooltip=t("player.play"), size=20,
                                 background=self._background)
        play_button.pack(side="left")
        scale = ttk.Scale(player_frame, from_=0, to=1, orient="horizontal", length=130)
        scale.pack(side="left", padx=4)
        time_label = ttk.Label(player_frame, text="—", width=14, anchor="w")
        time_label.pack(side="left")

        file_frame = tk.Frame(grid, background=self._background)
        file_frame.grid(row=row, column=2, sticky="w", padx=4)
        file_label = ttk.Label(file_frame, text="", foreground="#1a5fb4", width=22, anchor="e")
        trash = IconButton(file_frame, "trash", lambda: None, tooltip=t("sfx_panel.remove"), hover_color="#c62828",
                           size=16, background=self._background)
        file_label.pack(side="left")
        trash.pack(side="left")
        upload = ttk.Button(grid, text=t("sfx_panel.replace"), width=-12)
        upload.grid(row=row, column=3, sticky="e", padx=(4, 8))

        player = PreviewPlayer(self._backend)
        item = _Row(resource, player, play_button, scale, time_label, file_label, trash, upload)
        self._rows[resource.id] = item
        play_button._command = lambda r=item: self._toggle(r)
        trash._command = lambda r=item: self._remove_replacement(r)
        upload.configure(command=lambda r=item: self._choose_file(r))
        scale.bind("<ButtonPress-1>", lambda _e, r=item: setattr(r, "dragging", True), add="+")
        scale.bind("<B1-Motion>", lambda _e, r=item: self._preview_drag(r), add="+")
        scale.bind("<ButtonRelease-1>", lambda _e, r=item: self._seek_released(r), add="+")
        self._paint_source(item)

    # ------------------------------------------------------------------ état d'une ligne

    def refresh(self) -> None:
        """Remet les lignes à jour d'après le contrôleur (nouveau mod, modification, remise à zéro…)."""
        if not self._built:
            return
        self._stop_current()
        for item in self._rows.values():
            if self._controller.resource_file(item.resource.id) != item.source:
                item.loaded = False
            self._paint_source(item)
        self._prefetch([r for r in self._rows.values() if not r.loaded])

    def _paint_source(self, item: _Row) -> None:
        """Affiche le fichier de remplacement (ou rien) et le bon texte du bouton."""
        t = self._lang.t
        source = self._controller.resource_file(item.resource.id)
        item.source = source
        if source is None:
            item.file_label.configure(text="")
            item.trash.pack_forget()
            item.upload.configure(text=t("sfx_panel.replace"))
        else:
            name = source.name
            item.file_label.configure(text=name if len(name) <= 24 else name[:21] + "…")
            item.trash.pack(side="left")
            item.upload.configure(text=t("sfx_panel.change"))

    def _load_audio(self, item: _Row) -> None:
        """Charge dans le lecteur le son à écouter : le remplacement s'il existe, sinon l'original."""
        item.loaded = True
        item.player.load(self._controller.preview_wav(item.resource))
        item.scale.configure(to=max(item.player.duration, 0.001))
        item.scale.set(0)
        self._paint_player(item)

    def _prefetch(self, items: list[_Row]) -> None:
        """Charge les sons par petits lots, sans figer l'interface (les durées apparaissent peu à peu)."""
        batch, rest = items[:PREFETCH_BATCH], items[PREFETCH_BATCH:]
        for item in batch:
            if not item.loaded:
                self._load_audio(item)
        if rest:
            self.after(5, lambda: self._prefetch(rest) if self.winfo_exists() else None)

    def _paint_player(self, item: _Row) -> None:
        """Icône du bouton, position du curseur et temps affiché, selon l'état du lecteur."""
        t, player = self._lang.t, item.player
        if player.state == "unavailable":
            item.play_button.set_icon("play", t("player.unavailable"))
            item.scale.state(["disabled"])
            item.time_label.configure(text="—")
            return
        item.scale.state(["!disabled"])
        icon = PLAYING_ICON.get(player.state, "play")
        tip = {"playing": t("player.pause"), "finished": t("player.replay")}.get(player.state, t("player.play"))
        item.play_button.set_icon(icon, tip)
        if not item.dragging:
            item.scale.set(player.position)
        item.time_label.configure(text=f"{format_time(player.position)} / {format_time(player.duration)}")

    # ------------------------------------------------------------------ lecture

    def _toggle(self, item: _Row) -> None:
        if not item.loaded:
            self._load_audio(item)
        if item.player.state == "unavailable":
            return
        if self._current is not None and self._current is not item:
            self._stop_current()                      # un seul son à la fois
        item.player.toggle()
        self._current = item if item.player.state == "playing" else self._current
        self._paint_player(item)
        if item.player.state == "playing":
            self._schedule_tick()

    def _stop_current(self) -> None:
        item, self._current = self._current, None
        if item is not None:
            item.player.stop()
            if item.player.state != "unavailable":
                self._paint_player(item)
        elif self._built:
            self._backend.stop()

    def _schedule_tick(self) -> None:
        if self._tick_job is None:
            self._tick_job = self.after(50, self._tick)

    def _tick(self) -> None:
        """Met à jour le temps pendant la lecture et détecte la fin du son."""
        self._tick_job = None
        item = self._current
        if item is None:
            return
        state = item.player.update()
        self._paint_player(item)
        if state == "playing":
            self._schedule_tick()

    def _preview_drag(self, item: _Row) -> None:
        """Pendant le glissement du curseur : affiche le temps visé sans jouer."""
        item.time_label.configure(text=f"{format_time(item.scale.get())} / {format_time(item.player.duration)}")

    def _seek_released(self, item: _Row) -> None:
        """Curseur relâché : se placer à cet instant (la lecture continue si elle était en cours)."""
        item.dragging = False
        if item.player.state == "unavailable":
            return
        item.player.seek(item.scale.get())
        if item.player.state == "playing":
            self._current = item
            self._schedule_tick()
        self._paint_player(item)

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
        if self._current is item:
            self._stop_current()
        self._paint_source(item)
        self._load_audio(item)  # on écoute désormais le nouveau fichier (ou l'original si retiré)

    # ------------------------------------------------------------------ fin de vie

    def _on_destroy(self, _event: tk.Event) -> None:
        if self._tick_job is not None:
            try:
                self.after_cancel(self._tick_job)
            except tk.TclError:
                pass
        self._backend.stop()