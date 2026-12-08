"""Sous-onglets « Effets sonores » et « Musiques » : tableau de sons avec lecteurs et remplacement.
SFX and Music sub-tabs: a table of sounds with players and a replace button.

Colonnes : Description (icône + nom) | Ressource d'origine (lecteur) | Ressource modifiée (lecteur) | Action.
La ligne de titres des colonnes reste épinglée en haut ; chaque groupe peut être replié (accordéon).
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
BASE_X = 8              # marge gauche des groupes de plus haut niveau (alignés à gauche)
INDENT = 20             # décalage par niveau d'imbrication (petit : on voit la hiérarchie sans gaspiller la place)
SOUND_EXTRA = 10        # un son est décalé un peu plus que les groupes de son niveau
CHEVRON_SIZE = 16       # taille du chevron qui replie / déplie un groupe
SEPARATOR_COLOR = "#9aa3ad"
PLAYING_ICON = {"playing": "pause", "finished": "refresh"}  # icône du bouton selon l'état (sinon : lecture)
PREFETCH_BATCH = 12     # lignes préparées par « tour » d'arrière-plan à l'ouverture de l'onglet
DESCRIPTION_WRAP = 300  # largeur (pixels) à partir de laquelle une description passe à la ligne
PLAYER_COLUMN = 240     # largeur minimale des colonnes « origine » et « modifiée »
ACTION_COLUMN = 110
COLUMNS = 4             # description | origine | modifiée | action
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
class _Group:
    """Un groupe repliable (titre cliquable avec un chevron). / A collapsible group."""

    expanded: bool = True
    chevron: IconButton | None = None


@dataclass
class _Visual:
    """Un élément de la liste (ligne, titre, trait) et les groupes qui le contiennent.
    Il n'est affiché que si TOUS ses groupes parents sont dépliés.
    """

    widgets: list
    ancestors: tuple[_Group, ...]
    row: "_Row | None" = None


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
        self._visuals: list[_Visual] = []      # tous les éléments de la liste, dans l'ordre
        self._built = False
        self._current: _Control | None = None  # le lecteur en cours de lecture (un seul à la fois)
        self._tick_job: str | None = None
        self._header: tk.Frame | None = None   # ligne de titres des colonnes (épinglée)
        self._photos: dict[str, ImageTk.PhotoImage | None] = {}   # cache des icônes (références gardées !)
        self._bold = tkfont.nametofont("TkDefaultFont").copy()
        self._bold.configure(weight="bold")
        self._background = ttk.Style().lookup("TFrame", "background") or "#f0f0f0"
        self._backend = default_backend()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text=lang.t(HINT_KEYS.get(category, "sfx_panel.hint")), foreground="#666666").grid(
            row=0, column=0, sticky="w", pady=(0, 4))
        self._list = ScrollableFrame(self, orient="vertical", height=64)
        self._list.grid(row=2, column=0, sticky="nsew")
        grid = self._list.inner
        # L'espace en plus est réparti entre les trois colonnes de contenu (2 : 1 : 1) pour qu'elles restent équilibrées.
        grid.columnconfigure(0, weight=2, minsize=200)
        grid.columnconfigure(1, weight=1, minsize=PLAYER_COLUMN)
        grid.columnconfigure(2, weight=1, minsize=PLAYER_COLUMN)
        grid.columnconfigure(3, minsize=ACTION_COLUMN)
        grid.bind("<Configure>", self._sync_header_columns, add="+")  # la ligne de titres suit la largeur des colonnes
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
                row=0, column=0, columnspan=COLUMNS, sticky="w", padx=8, pady=8)
            return
        self._build_header()
        icon_groups = self._groups_with_icons(entries)

        row_index, first_top_group = 0, True
        stack: list[_Group] = []                 # les groupes ouverts, du plus haut niveau au plus profond
        stack_ids: list[int] = []                # leur numéro d'entrée (pour retrouver « ce groupe a-t-il des icônes ? »)
        for index, entry in enumerate(entries):
            if entry.kind == "group_start":
                if entry.depth == 0:             # trait de démarcation UNIQUEMENT entre grands groupes
                    if not first_top_group:
                        self._separator(row_index)
                        row_index += 1
                    first_top_group = False
                group = self._group_header(row_index, entry, tuple(stack))
                stack.append(group)
                stack_ids.append(index)
                row_index += 1
            elif entry.kind == "group_end":
                stack.pop()
                stack_ids.pop()
            else:
                reserve_icon = bool(stack_ids) and stack_ids[-1] in icon_groups
                self._sound_row(row_index, entry, tuple(stack), reserve_icon)
                row_index += 1
        self._prefetch(list(self._rows.values()))

    @staticmethod
    def _groups_with_icons(entries: list[AudioEntry]) -> set[int]:
        """Les groupes dont au moins un son (direct) a une icône : leurs sons réservent la place de l'icône,
        pour que tous les textes d'un même groupe restent alignés.
        """
        result: set[int] = set()
        stack: list[int] = []
        for index, entry in enumerate(entries):
            if entry.kind == "group_start":
                stack.append(index)
            elif entry.kind == "group_end":
                stack.pop()
            elif entry.icon and stack:
                result.add(stack[-1])
        return result

    def _report_missing_texts(self, table) -> None:
        """Écrit dans la console les textes qui manquent (et font masquer des sons) : aide pour compléter la langue."""
        missing = missing_texts(self._lang, table, self._category)
        if missing:
            shown = ", ".join(missing[:40]) + (f" … (+{len(missing) - 40})" if len(missing) > 40 else "")
            print(f"[{self._category}] {len(missing)} texte(s) manquant(s) dans la langue « {self._lang.language} » : "
                  f"{shown}", file=sys.stderr)

    # ------------------------------------------------------------------ en-tête épinglé

    def _darker(self, color: str, factor: float = 0.93) -> str:
        """Une teinte un peu plus foncée que `color`. / A slightly darker shade of `color`."""
        red, green, blue = (value // 256 for value in self.winfo_rgb(color))
        return f"#{int(red * factor):02x}{int(green * factor):02x}{int(blue * factor):02x}"

    def _build_header(self) -> None:
        """Ligne de titres des colonnes, au-dessus de la liste : elle ne défile pas. Fond plus foncé + trait dessous.
        La colonne « Action » n'a pas de titre : son bouton est explicite.
        """
        t = self._lang.t
        header_background = self._darker(self._background)
        outer = tk.Frame(self, background=header_background)
        outer.grid(row=1, column=0, sticky="ew")
        self._header = tk.Frame(outer, background=header_background)
        self._header.pack(anchor="w")
        for column, key in ((0, "col_description"), (1, "col_original"), (2, "col_modified")):
            tk.Label(self._header, text=t("audio_panel." + key), font=self._bold, background=header_background,
                     anchor="w").grid(row=0, column=column, sticky="w", padx=(BASE_X + 4 if column == 0 else 4, 4), pady=5)
        self._header.columnconfigure(3, minsize=ACTION_COLUMN)
        tk.Frame(outer, height=1, background=SEPARATOR_COLOR).pack(fill="x", side="bottom")

    def _sync_header_columns(self, _event: tk.Event | None = None) -> None:
        """Donne à chaque colonne du titre la largeur réelle de la même colonne de la liste (alignement exact)."""
        if self._header is None:
            return
        grid = self._list.inner
        for column in range(COLUMNS):
            width = grid.grid_bbox(column, 0)[2]
            if width > 1:
                self._header.columnconfigure(column, minsize=width, weight=0)

    # ------------------------------------------------------------------ éléments communs

    def _add_visual(self, widgets: list, ancestors: tuple[_Group, ...], row: _Row | None = None) -> None:
        self._visuals.append(_Visual(widgets, ancestors, row))

    def _separator(self, row: int) -> None:
        """Ligne de démarcation entre deux grands groupes. / Divider line between two top-level groups."""
        line = tk.Frame(self._list.inner, height=1, background=SEPARATOR_COLOR)
        line.grid(row=row, column=0, columnspan=COLUMNS, sticky="ew", pady=(6, 4))
        self._add_visual([line], ())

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

    # ------------------------------------------------------------------ groupes (accordéon)

    def _group_header(self, row: int, entry: AudioEntry, ancestors: tuple[_Group, ...]) -> _Group:
        """Titre d'un groupe : chevron + (icône) + nom en gras. Un clic sur le titre replie / déplie le groupe."""
        group = _Group()
        frame = tk.Frame(self._list.inner, background=self._background)
        top_level = entry.depth == 0
        frame.grid(row=row, column=0, columnspan=COLUMNS, sticky="w", padx=(BASE_X + entry.depth * INDENT, 4),
                   pady=(4, 2) if top_level else (2, 1))
        group.chevron = IconButton(frame, "chevron_down", lambda g=group: self._toggle_group(g), color="#555555",
                                   hover_color="#1a5fb4", size=CHEVRON_SIZE, background=self._background)
        group.chevron.pack(side="left", padx=(0, 4))
        if entry.icon:
            self._icon_holder(frame, entry.icon).pack(side="left")
        title = tk.Label(frame, text=entry.text, font=self._bold, background=self._background, cursor="hand2")
        title.pack(side="left")
        title.bind("<Button-1>", lambda _e, g=group: self._toggle_group(g))
        self._add_visual([frame], ancestors)
        return group

    def _toggle_group(self, group: _Group) -> None:
        """Replie ou déplie un groupe : tout ce qu'il contient (sous-groupes compris) est caché ou réaffiché."""
        group.expanded = not group.expanded
        group.chevron.set_icon("chevron_down" if group.expanded else "chevron_right")
        for visual in self._visuals:
            if group not in visual.ancestors:
                continue
            visible = all(parent.expanded for parent in visual.ancestors)
            for widget in visual.widgets:
                widget.grid() if visible else widget.grid_remove()
            if not visible and visual.row is not None and self._current in (visual.row.original, visual.row.modified):
                self._stop_current()   # le son en cours disparaît de l'écran : on l'arrête

    # ------------------------------------------------------------------ lignes de sons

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

    def _sound_row(self, row: int, entry: AudioEntry, ancestors: tuple[_Group, ...], reserve_icon: bool) -> None:
        """Une ligne : [icône + description] [lecteur d'origine] [lecteur modifié + fichier] [bouton]."""
        t = self._lang.t
        grid, resource = self._list.inner, entry.resource
        indent = BASE_X + entry.depth * INDENT + SOUND_EXTRA   # un son est décalé sous le titre de son groupe

        left = tk.Frame(grid, background=self._background)
        left.grid(row=row, column=0, sticky="ew", padx=(indent, 4), pady=2)
        if entry.icon or reserve_icon:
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
        self._add_visual([left, original_frame, modified_cell, upload], ancestors, item)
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