"""Organisation de la liste des effets sonores (sans Tkinter). / Layout of the sound effects list.

Transforme l'arbre `sfx` de game_resources.json et les textes de la langue courante en une liste à plat
d'entrées à afficher, dans l'ordre : début de groupe, sons, fin de groupe.

Règle d'affichage (pour que la liste reste correcte quoi qu'on ajoute, modifie ou retire) :
  - un SON sans libellé dans les fichiers de langue (clé « sfx.<chemin>.<clé> ») n'est pas affiché ;
  - un GROUPE sans titre (clé « sfx.<chemin>._name ») n'est pas affiché, ni son contenu,
    sauf les groupes numérotés de `levels`, qui prennent le nom du niveau ;
  - un groupe qui ne contient aucun son affichable n'est pas affiché.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.language_manager import LanguageManager
from app.models.resource_table import Resource, ResourceGroup, ResourceTable


@dataclass(frozen=True)
class SfxEntry:
    kind: str                       # "group_start" | "group_end" | "sound"
    depth: int                      # niveau d'imbrication (0 = grand groupe)
    text: str = ""                  # titre du groupe, ou libellé du son
    icon: str | None = None         # chemin relatif de l'icône de l'entité (ex. assets/icons/characters/buzz.ico)
    resource: Resource | None = None


def _group_title(lang: LanguageManager, group: ResourceGroup) -> str | None:
    """Titre d'un groupe, ou None s'il n'en a pas. / Title of a group, or None."""
    key = ".".join(group.path) + "._name"
    if lang.has(key):
        return lang.t(key)
    if len(group.path) >= 2 and group.path[-2] == "levels" and group.path[-1].isdigit():
        return lang.level_label(int(group.path[-1]))  # les groupes « levels.N » portent le nom du niveau
    return None


def _sound_label(lang: LanguageManager, resource: Resource) -> str | None:
    key = ".".join(resource.category) + "." + resource.key
    return lang.t(key) if lang.has(key) else None


def _visit(lang: LanguageManager, group: ResourceGroup, depth: int) -> list[SfxEntry]:
    entries: list[SfxEntry] = []
    for child in group.children:
        if isinstance(child, ResourceGroup):
            inner = _visit(lang, child, depth + 1)
            title = _group_title(lang, child)
            if title is not None and inner:
                entries.append(SfxEntry("group_start", depth, title, child.icon))
                entries.extend(inner)
                entries.append(SfxEntry("group_end", depth))
        else:
            label = _sound_label(lang, child)
            if label is not None:
                entries.append(SfxEntry("sound", depth, label, group.icon, child))
    return entries


def build_sfx_entries(lang: LanguageManager, table: ResourceTable, top: str = "sfx") -> list[SfxEntry]:
    """La liste à plat des entrées à afficher. / The flat list of entries to display."""
    return _visit(lang, table.tree(top), 0)