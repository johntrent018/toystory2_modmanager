"""Sous-onglets « Effets sonores » et « Musiques » : tableau de sons avec lecteurs et remplacement.
SFX and musics sub-tabs: a table of sounds with players and a replace button.

Colonnes : Description (icône + nom) | Ressource d'origine (lecteur) | Ressource modifiée (lecteur) | Action.
La ligne de titres des colonnes reste épinglée en haut ; chaque groupe peut être replié (accordéon).

PERFORMANCE : les widgets d'un groupe ne sont créés que lorsqu'on le DÉPLIE pour la première fois (un onglet
« Effets sonores » replié n'affiche que quelques titres, donc s'ouvre instantanément). « Tout déplier » construit
les groupes restants par petites tranches de temps, sans figer la fenêtre.
"""
from __future__ import annotations

import sys
import time
import tkinter as tk
from dataclasses import dataclass, field
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont
from pathlib import Path

from PIL import Image, ImageTk

from app.app_paths import resource_path
from app.controllers.create_mod_controller import CreateModController
from app.language_manager import LanguageManager
from app.models.audio import PreviewPlayer, default_backend, format_time
from app.models.resource_table import Resource, get_resources
from app.views.audio_layout import AudioEntry, build_audio_entries, missing_texts
from app.views.widgets import IconButton, ScrollableFrame, Tooltip
from app.models.audio_language import spoken_language
from app.views.exe_info import flag_image

ICON_SIZE = 24          # taille de l'icône de l'entité qui émet le son
BASE_X = 8              # marge gauche des groupes de plus haut niveau (alignés à gauche)
INDENT = 20             # décalage par niveau d'imbrication
SOUND_EXTRA = 10        # un son est décalé un peu plus que les groupes de son niveau
CHEVRON_SIZE = 16       # taille du chevron qui replie / déplie un groupe
SEPARATOR_COLOR = "#9aa3ad"
PLAYING_ICON = {"playing": "pause", "finished": "refresh"}  # icône du bouton selon l'état (sinon : lecture)
PREFETCH_BATCH = 12     # lignes préparées par « tour » d'arrière-plan
BUILD_BUDGET = 0.03     # secondes de construction de groupes par « tour » pour « Tout déplier »
COLUMNS = 4             # description | origine | modifiée | action
FLAG_HEIGHT = 14        # hauteur du drapeau de langue affiché à gauche d'une réplique
FLAG_SPACE = 26         # largeur réservée pour ce drapeau dans la description
FLAG_ONLY_IF_FOREIGN = False   # False : drapeau sur toute voix reconnue ; True : seulement si elle n'est pas dans la langue du jeu

# Largeurs des colonnes en pixels. Elles sont FIXES : ni le contenu affiché, ni les groupes dépliés ne les changent
# (les textes trop longs passent à la ligne ou sont raccourcis). Seule la colonne « description » s'élargit avec la fenêtre.
COL_DESCRIPTION = 290   # largeur minimale de la colonne description
COL_PLAYER = 232        # colonnes « origine » et « modifiée »
COL_ACTION = 104
FILE_NAME_MAX = 24      # nombre de caractères du nom de fichier affichés avant « … »

HINT_KEYS = {"sfx": "sfx_panel.hint", "musics": "audio_panel.hint_musics"}
EXPANDED_BY_DEFAULT = {"sfx": False, "musics": True}  # effets sonores : tout replié au départ (beaucoup de lignes)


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
class _Slot:
    """Un son à afficher et sa ligne de grille (réservée d'avance, même si ses widgets ne sont pas encore créés)."""

    entry: AudioEntry
    row: int


@dataclass(eq=False)
class _Group:
    """Un groupe repliable. Ses widgets ne sont créés qu'au premier dépliage. / A collapsible group, built lazily."""

    entry: AudioEntry
    row: int                                  # ligne de grille de son titre
    separator_row: int | None                 # ligne du trait au-dessus (grands groupes seulement, sauf le premier)
    parent: "_Group | None"
    expanded: bool
    has_icons: bool                           # un de ses sons a une icône : tous réservent la place de l'icône
    chain: tuple["_Group", ...] = ()          # du groupe de plus haut niveau jusqu'à celui-ci inclus
    items: list = field(default_factory=list)  # ses sous-groupes et ses sons, dans l'ordre
    built: bool = False
    chevron: IconButton | None = None


@dataclass
class _Visual:
    """Un élément créé de la liste (ligne, titre, trait) et les groupes qui le contiennent.
    Il n'est affiché que si TOUS ses groupes parents sont dépliés.
    """

    widgets: list
    ancestors: tuple[_Group, ...]
    row: "_Row | None" = None

@dataclass
class _Row:
    """Les widgets d'UNE ligne (un son). Le lecteur « modifié » n'est créé qu'au premier fichier choisi."""

    resource: Resource
    original: _Control
    modified_cell: tk.Frame
    placeholder: ttk.Label      # « — » tant qu'aucun fichier n'est choisi
    upload: ttk.Button
    modified: _Control | None = None
    modified_player: tk.Frame | None = None   # lecteur de la colonne « modifiée »
    file_frame: tk.Frame | None = None        # nom du fichier choisi + poubelle
    file_label: ttk.Label | None = None
    trash: IconButton | None = None
    source: object = None       # FileSource de remplacement actuellement pris en compte (ou None)
    description: tk.Label | None = None        # texte de la description (nom ou réplique)
    description_frame: tk.Frame | None = None  # cellule qui contient [icône][drapeau][description]
    default_text: str = ""                     # texte dans la langue de l'interface
    flag_label: tk.Label | None = None         # drapeau de la langue parlée (créé seulement si besoin)
    flag_tooltip: Tooltip | None = None

class AudioPanel(ttk.Frame):
    """Contenu d'un sous-onglet de sons (« sfx » ou « musics »). Vue passive : l'état est dans le contrôleur.

    Les sons ne sont pas gardés en mémoire (on ne lit que leur en-tête pour la durée) : une musique de
    plusieurs minutes n'est lue qu'au moment où on l'écoute.
    """

    def __init__(self, parent: tk.Misc, controller: CreateModController, lang: LanguageManager, category: str) -> None:
        super().__init__(parent, padding=(0, 6, 0, 0))
        self._controller = controller
        self._lang = lang
        self._category = category              # "sfx" ou "musics"
        self._default_expanded = EXPANDED_BY_DEFAULT.get(category, True)
        self._rows: dict = {}                  # ResourceId → _Row (seulement les lignes déjà créées)
        self._visuals: list[_Visual] = []      # tous les éléments déjà créés, dans l'ordre de création
        self._groups: list[_Group] = []        # tous les groupes (créés ou non), dans l'ordre d'affichage
        self._top_items: list = []             # groupes (et sons) de plus haut niveau
        self._pending: list[_Group] = []       # groupes qui restent à construire pour « Tout déplier »
        self._built = False
        self._current: _Control | None = None  # le lecteur en cours de lecture (un seul à la fois)
        self._tick_job: str | None = None
        self._header: tk.Frame | None = None   # ligne de titres des colonnes (épinglée)
        self._photos: dict[str, ImageTk.PhotoImage | None] = {}   # cache des icônes (références gardées !)
        self._bold = tkfont.nametofont("TkDefaultFont").copy()
        self._bold.configure(weight="bold")
        self._background = ttk.Style().lookup("TFrame", "background") or "#f0f0f0"
        self._backend = default_backend()

        t = lang.t
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        top = ttk.Frame(self)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        top.columnconfigure(0, weight=1)
        ttk.Label(top, text=t(HINT_KEYS.get(category, "sfx_panel.hint")), foreground="#666666").grid(row=0, column=0, sticky="w")
        ttk.Button(top, text=t("audio_panel.expand_all"), command=self._expand_all).grid(row=0, column=1, padx=(8, 0))
        ttk.Button(top, text=t("audio_panel.collapse_all"), command=self._collapse_all).grid(row=0, column=2, padx=(6, 0))

        self._list = ScrollableFrame(self, orient="vertical", height=64)
        self._list.grid(row=2, column=0, sticky="nsew")
        grid = self._list.inner
        grid.columnconfigure(0, weight=1, minsize=COL_DESCRIPTION)   # seule colonne qui s'élargit avec la fenêtre
        for column, width in ((1, COL_PLAYER), (2, COL_PLAYER), (3, COL_ACTION)):
            grid.columnconfigure(column, weight=0, minsize=width)
        grid.bind("<Configure>", self._sync_header_columns, add="+")  # la ligne de titres suit les colonnes
        self.bind("<Map>", lambda _e: self.ensure_built(), add="+")     # construit à la première ouverture
        self.bind("<Unmap>", lambda _e: self._stop_current(), add="+")  # on quitte le sous-onglet : silence
        self.bind("<Destroy>", self._on_destroy, add="+")

    # ------------------------------------------------------------------ construction

    def ensure_built(self) -> None:
        """Prépare le tableau (titres de colonnes + groupes de plus haut niveau) si ce n'est pas déjà fait."""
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
        self._plan(entries)
        for item in self._top_items:
            if isinstance(item, _Group):
                if item.separator_row is not None:
                    self._separator(item.separator_row)
                self._create_group_header(item)
            else:
                self._create_sound_row(item, None)
        if self._default_expanded:
            for group in [g for g in self._groups if g.expanded]:
                self._build_children(group)   # ouverts d'emblée (peu de lignes) : construits tout de suite
        self._sync_header_columns()

    def _plan(self, entries: list[AudioEntry]) -> None:
        """Prépare l'arbre des groupes SANS créer de widget : attribue à chaque titre et à chaque son sa ligne de grille.
        Plan the group tree without creating widgets: give every title and sound its grid row.
        """
        icon_groups = self._groups_with_icons(entries)
        stack: list[_Group] = []
        stack_ids: list[int] = []
        row, first_top = 0, True
        for index, entry in enumerate(entries):
            if entry.kind == "group_start":
                separator_row = None
                if entry.depth == 0:             # trait de démarcation UNIQUEMENT entre grands groupes
                    if not first_top:
                        separator_row = row
                        row += 1
                    first_top = False
                parent = stack[-1] if stack else None
                group = _Group(entry, row, separator_row, parent, self._default_expanded, index in icon_groups)
                group.chain = (parent.chain if parent else ()) + (group,)
                (parent.items if parent else self._top_items).append(group)
                self._groups.append(group)
                stack.append(group)
                stack_ids.append(index)
                row += 1
            elif entry.kind == "group_end":
                stack.pop()
                stack_ids.pop()
            else:
                (stack[-1].items if stack else self._top_items).append(_Slot(entry, row))
                row += 1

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
        for column, width in ((0, COL_DESCRIPTION), (1, COL_PLAYER), (2, COL_PLAYER), (3, COL_ACTION)):
            self._header.columnconfigure(column, minsize=width)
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

    def _create_group_header(self, group: _Group) -> None:
        """Titre d'un groupe : chevron + (icône) + nom en gras. Un clic sur le titre replie / déplie le groupe."""
        entry = group.entry
        frame = tk.Frame(self._list.inner, background=self._background)
        top_level = entry.depth == 0
        frame.grid(row=group.row, column=0, columnspan=COLUMNS, sticky="w", padx=(BASE_X + entry.depth * INDENT, 4),
                   pady=(4, 2) if top_level else (2, 1))
        group.chevron = IconButton(frame, "chevron_down" if group.expanded else "chevron_right",
                                   lambda g=group: self._toggle_group(g), color="#555555", hover_color="#1a5fb4",
                                   size=CHEVRON_SIZE, background=self._background)
        group.chevron.pack(side="left", padx=(0, 4))
        if entry.icon:
            self._icon_holder(frame, entry.icon).pack(side="left")
        title = tk.Label(frame, text=entry.text, font=self._bold, background=self._background, cursor="hand2")
        title.pack(side="left")
        title.bind("<Button-1>", lambda _e, g=group: self._toggle_group(g))
        self._add_visual([frame], group.chain[:-1])

    def _build_children(self, group: _Group) -> None:
        """Crée les widgets du contenu d'un groupe (une seule fois). / Create a group's content widgets (once)."""
        if group.built:
            return
        group.built = True
        new_rows: list[_Row] = []
        for item in group.items:
            if isinstance(item, _Group):
                self._create_group_header(item)
            else:
                new_rows.append(self._create_sound_row(item, group))
        self._prefetch(new_rows)

    def _toggle_group(self, group: _Group) -> None:
        """Replie ou déplie un groupe : tout ce qu'il contient (sous-groupes compris) est caché ou réaffiché."""
        group.expanded = not group.expanded
        self._set_chevron(group)
        if group.expanded and not group.built:
            self._build_children(group)       # premier dépliage : on crée les lignes maintenant
        self._apply_visibility(group)

    @staticmethod
    def _set_chevron(group: _Group) -> None:
        if group.chevron is not None:
            group.chevron.set_icon("chevron_down" if group.expanded else "chevron_right")

    def _apply_visibility(self, group: _Group | None = None) -> None:
        """Affiche ou cache les éléments créés selon l'état déplié/replié de leurs groupes parents.
        `group` : ne traiter que ce qu'il contient (sinon tout).
        """
        for visual in self._visuals:
            if group is not None and group not in visual.ancestors:
                continue
            visible = all(parent.expanded for parent in visual.ancestors)
            for widget in visual.widgets:
                widget.grid() if visible else widget.grid_remove()
            if not visible and visual.row is not None and self._current is not None and (
                    self._current is visual.row.original or self._current is visual.row.modified):
                self._stop_current()   # le son en cours disparaît de l'écran : on l'arrête

    def _expand_all(self) -> None:
        """Déplie tout. Les groupes jamais ouverts sont construits par petites tranches (la fenêtre reste réactive)."""
        self.ensure_built()
        for group in self._groups:
            group.expanded = True
            self._set_chevron(group)
        self._pending = [g for g in self._groups if not g.built]
        self._apply_visibility()
        self._build_pending()

    def _build_pending(self) -> None:
        deadline = time.perf_counter() + BUILD_BUDGET
        while self._pending and time.perf_counter() < deadline:
            self._build_children(self._pending.pop(0))
        if self._pending:
            self.after(1, self._build_pending)

    def _collapse_all(self) -> None:
        """Replie tout (instantané : on ne fait que cacher). / Collapse everything (instant: only hides)."""
        self.ensure_built()
        self._pending.clear()
        for group in self._groups:
            group.expanded = False
            self._set_chevron(group)
        self._apply_visibility()

    # ------------------------------------------------------------------ lignes de sons

    def _make_control(self, parent: tk.Misc) -> _Control:
        """Un lecteur : bouton lecture/pause, curseur de position, temps « courant / durée »."""
        t = self._lang.t
        play_button = IconButton(parent, "play", lambda: None, tooltip=t("player.play"), size=20, background=self._background)
        play_button.pack(side="left")
        scale = ttk.Scale(parent, from_=0, to=1, orient="horizontal", length=84)
        scale.pack(side="left", padx=4)
        time_label = ttk.Label(parent, text="—", width=14, anchor="w")
        time_label.pack(side="left")
        control = _Control(PreviewPlayer(self._backend), play_button, scale, time_label)
        play_button._command = lambda c=control: self._toggle(c)
        scale.bind("<ButtonPress-1>", lambda _e, c=control: setattr(c, "dragging", True), add="+")
        scale.bind("<B1-Motion>", lambda _e, c=control: self._preview_drag(c), add="+")
        scale.bind("<ButtonRelease-1>", lambda _e, c=control: self._seek_released(c), add="+")
        return control

    def _create_sound_row(self, slot: _Slot, group: _Group | None) -> _Row:
        """Une ligne : [icône + description] [lecteur d'origine] [lecteur modifié + fichier] [bouton].
        Toutes les cellules sont alignées en haut : les deux lecteurs sont donc exactement à la même hauteur.
        """
        t = self._lang.t
        entry = slot.entry
        grid, resource, row = self._list.inner, entry.resource, slot.row
        indent = BASE_X + entry.depth * INDENT + SOUND_EXTRA   # un son est décalé sous le titre de son groupe
        holder = entry.icon or (group is not None and group.has_icons)

        left = tk.Frame(grid, background=self._background)
        left.grid(row=row, column=0, sticky="nw", padx=(indent, 4), pady=2)
        if holder:
            self._icon_holder(left, entry.icon).pack(side="left", anchor="n")
        wrap = max(90, COL_DESCRIPTION - indent - 4 - (ICON_SIZE + 6 if holder else 0) - 8)   # ne dépasse jamais la colonne
        if resource.lang_md5:   # un drapeau de langue pourra s'afficher à gauche du texte : on lui réserve sa place
            wrap = max(90, wrap - FLAG_SPACE)
        description = tk.Label(left, text=entry.text, background=self._background, anchor="w", justify="left",
                               wraplength=wrap)
        description.pack(side="left", anchor="n", padx=(2, 0))

        original_frame = tk.Frame(grid, background=self._background)
        original_frame.grid(row=row, column=1, sticky="nw", padx=4, pady=2)
        original = self._make_control(original_frame)

        modified_cell = tk.Frame(grid, background=self._background)
        modified_cell.grid(row=row, column=2, sticky="nw", padx=4, pady=2)
        placeholder = ttk.Label(modified_cell, text="—", foreground="#999999")

        upload = ttk.Button(grid, text=t("sfx_panel.replace"), width=-10)
        upload.grid(row=row, column=3, sticky="ne", padx=(4, 8), pady=2)

        item = _Row(resource, original, modified_cell, placeholder, upload,
                    description=description, description_frame=left, default_text=entry.text)
        self._rows[resource.id] = item
        upload.configure(command=lambda r=item: self._choose_file(r))
        self._add_visual([left, original_frame, modified_cell, upload], group.chain if group else (), item)
        self._paint_source(item)
        return item

    def _ensure_modified(self, item: _Row) -> None:
        """Crée (une seule fois) le lecteur et le nom de fichier de la colonne « modifiée »."""
        if item.modified is not None:
            return
        t = self._lang.t
        item.modified_player = tk.Frame(item.modified_cell, background=self._background)
        item.modified = self._make_control(item.modified_player)
        item.file_frame = tk.Frame(item.modified_cell, background=self._background)
        item.file_label = ttk.Label(item.file_frame, text="", foreground="#1a5fb4")
        item.file_label.pack(side="left")
        item.trash = IconButton(item.file_frame, "trash", lambda r=item: self._remove_replacement(r),
                                tooltip=t("sfx_panel.remove"), hover_color="#c62828", size=16, background=self._background)
        item.trash.pack(side="left", padx=(4, 0))

    # ------------------------------------------------------------------ état d'une ligne

    def refresh(self) -> None:
        """Remet les lignes déjà créées à jour d'après le contrôleur (nouveau mod, modification, remise à zéro…)."""
        if not self._built:
            return
        self._stop_current()
        for item in self._rows.values():
            if self._controller.resource_file(item.resource.id) != item.source:
                if item.modified is not None:
                    item.modified.loaded = False
            self._paint_source(item)
        self._prefetch([r for r in self._rows.values()
                        if not r.original.loaded or (r.source is not None and not r.modified.loaded)])

    def reload_originals(self) -> None:
        """Le dossier du jeu a changé (peut-être une autre édition, donc d'autres sons) : on relit les sons d'origine.
        The game folder changed (maybe another edition, so other sounds): reread the original sounds.
        """
        if not self._built:
            return                              # rien n'a encore été lu : les lignes créées plus tard liront le bon dossier
        self._stop_current()
        for item in self._rows.values():
            item.original.loaded = False
        self._prefetch(list(self._rows.values()))

    def _paint_source(self, item: _Row) -> None:
        """Affiche (ou cache) le lecteur du fichier de remplacement, son nom et le bon texte du bouton."""
        t = self._lang.t
        source = self._controller.resource_file(item.resource.id)
        item.source = source
        for widget in (item.placeholder, item.modified_player, item.file_frame):
            if widget is not None:
                widget.pack_forget()
        if source is None:
            item.placeholder.pack(anchor="w")
            item.upload.configure(text=t("sfx_panel.replace"))
        else:
            self._ensure_modified(item)
            name = source.name
            item.file_label.configure(text=name if len(name) <= FILE_NAME_MAX else name[:FILE_NAME_MAX - 3] + "…")
            item.modified_player.pack(anchor="w")
            item.file_frame.pack(anchor="w")
            item.upload.configure(text=t("sfx_panel.change"))

    def _load_original(self, item: _Row) -> None:
        item.original.loaded = True
        path = self._controller.original_audio(item.resource)
        item.original.player.load(path)
        self._after_load(item.original)
        self._update_spoken_language(item, path)

    def _update_spoken_language(self, item: _Row, wav_path: Path | None) -> None:
        """Affiche la réplique dans la langue de la VOIX (celle du .wav), pas dans celle de l'interface, avec le drapeau
        de cette langue quand elle a été reconnue. Ne fait rien pour les sons sans empreintes MD5.
        Show the line in the language of the VOICE (the .wav's), not the interface's, with that language's flag when recognised.
        """
        if not item.resource.lang_md5 or item.description is None:
            return
        spoken = spoken_language(item.resource, wav_path, self._controller.game_exe_language())
        if spoken is None:                                          # langue du jeu inconnue et voix non identifiée
            item.description.configure(text=item.default_text)
            if item.flag_label is not None:
                item.flag_label.pack_forget()
            return
        key = ".".join(item.resource.category) + "." + item.resource.key
        text = self._lang.text_in(spoken.code, key) or item.default_text   # texte dans la langue de la voix (à défaut : le nôtre)
        wants_flag = spoken.identified and (spoken.foreign or not FLAG_ONLY_IF_FOREIGN)
        flag = flag_image(spoken.code, FLAG_HEIGHT) if wants_flag else None
        if item.flag_label is not None and flag is None:
            item.flag_label.pack_forget()
        if flag is None:
            # voix étrangère sans drapeau disponible : on écrit le code de langue pour ne pas perdre l'information
            item.description.configure(text=f"[{spoken.code}] {text}" if wants_flag and spoken.foreign else text)
            return
        tip = self._lang.t("audio_panel.spoken_in", language=self._lang.language_name(spoken.code))
        if item.flag_label is None:
            item.flag_label = tk.Label(item.description_frame, background=self._background, borderwidth=0)
            item.flag_tooltip = Tooltip(item.flag_label, tip)
        else:
            item.flag_tooltip.set_text(tip)
        item.flag_label.configure(image=flag)
        item.flag_label.image = flag                                # garder l'image en vie (piège de Tkinter)
        item.flag_label.pack(side="left", before=item.description, padx=(2, 0))   # à gauche du texte
        item.description.configure(text=text)

    def _load_modified(self, item: _Row) -> None:
        item.modified.loaded = True
        item.modified.player.load(self._controller.replacement_audio(item.resource))
        self._after_load(item.modified)

    def _after_load(self, control: _Control) -> None:
        control.scale.configure(to=max(control.player.duration, 0.001))
        control.scale.set(0)
        self._paint(control)

    def _prefetch(self, items: list[_Row]) -> None:
        """Prépare les durées par petits lots, sans figer l'interface (elles apparaissent peu à peu)."""
        batch, rest = items[:PREFETCH_BATCH], items[PREFETCH_BATCH:]
        for item in batch:
            if not item.original.loaded:
                self._load_original(item)
            if item.source is not None and item.modified is not None and not item.modified.loaded:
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
        if item.modified is not None and self._current is item.modified:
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
        self._pending.clear()
        self._backend.stop()