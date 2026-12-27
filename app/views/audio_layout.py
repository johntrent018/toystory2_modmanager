"""Organisation des listes de sons (effets sonores, musiques), sans Tkinter. / Layout of the sound lists.

Transforme l'arbre d'un type de ressource (`sfx`, `musics`) de game_resources.json et les textes de la langue
courante en une liste à plat d'entrées à afficher, dans l'ordre : début de groupe, sons, fin de groupe.

Règle d'affichage (pour que la liste reste correcte quoi qu'on ajoute, modifie ou retire) :
  - un SON sans libellé dans les fichiers de langue n'est pas affiché
    (clé « sfx.<chemin>.<clé> » ; les musiques de niveaux prennent le nom du niveau) ;
  - un GROUPE sans titre n'est pas affiché, ni son contenu
    (clé « <chemin>._name », ou « resource_groups.<chemin> » ; les groupes numérotés de `levels`
    prennent le nom du niveau) ;
  - un groupe qui ne contient aucun son affichable n'est pas affiché.

Icône d'un son : la sienne si elle est définie dans le JSON ("_icon" d'une ressource {"_path": …, "_icon": …}),
aucune si elle vaut false, sinon celle de son groupe.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.language_manager import LanguageManager
from app.models.resource_table import Resource, ResourceGroup, ResourceTable


@dataclass(frozen=True)
class AudioEntry:
    kind: str                       # "group_start" | "group_end" | "sound"
    depth: int                      # niveau d'imbrication (0 = grand groupe)
    text: str = ""                  # titre du groupe, ou libellé du son
    icon: str | None = None         # chemin relatif de l'icône (ex. assets/icons/characters/buzz.ico)
    resource: Resource | None = None


def _group_title_key(lang: LanguageManager, group: ResourceGroup) -> str | None:
    """La clé de langue qui donne le titre du groupe, ou None si aucune n'existe."""
    base = ".".join(group.path)
    for key in (base + "._name", "resource_groups." + base):
        if lang.has(key):
            return key
    return None


def _group_title(lang: LanguageManager, group: ResourceGroup) -> str | None:
    """Titre d'un groupe, ou None s'il n'en a pas. / Title of a group, or None."""
    key = _group_title_key(lang, group)
    if key is not None:
        return lang.t(key)
    if len(group.path) >= 2 and group.path[-2] == "levels" and group.path[-1].isdigit():
        return lang.level_label(int(group.path[-1]))  # les groupes « levels.N » portent le nom du niveau
    return None


def _sound_text_key(resource: Resource) -> str:
    return ".".join(resource.category) + "." + resource.key


def _sound_label(lang: LanguageManager, resource: Resource) -> str | None:
    """Libellé d'un son, ou None s'il n'en a pas. / Label of a sound, or None."""
    if resource.category == ("musics", "levels") and resource.key.isdigit():
        return lang.level_label(int(resource.key))  # la musique d'un niveau porte le nom du niveau
    key = _sound_text_key(resource)
    return lang.t(key) if lang.has(key) else None


def _sound_icon(resource: Resource, group: ResourceGroup) -> str | None:
    if isinstance(resource.icon, str):
        return resource.icon
    if resource.icon is False:
        return None
    return group.icon


def _visit(lang: LanguageManager, group: ResourceGroup, depth: int) -> list[AudioEntry]:
    entries: list[AudioEntry] = []
    for child in group.children:
        if isinstance(child, ResourceGroup):
            inner = _visit(lang, child, depth + 1)
            title = _group_title(lang, child)
            if title is not None and inner:
                entries.append(AudioEntry("group_start", depth, title, child.icon))
                entries.extend(inner)
                entries.append(AudioEntry("group_end", depth))
        else:
            label = _sound_label(lang, child)
            if label is not None:
                entries.append(AudioEntry("sound", depth, label, _sound_icon(child, group), child))
    return entries


def build_audio_entries(lang: LanguageManager, table: ResourceTable, top: str) -> list[AudioEntry]:
    """La liste à plat des entrées à afficher pour un type (« sfx », « musics »). / The flat list of entries."""
    return _visit(lang, table.tree(top), 0)


def missing_texts(lang: LanguageManager, table: ResourceTable, top: str) -> list[str]:
    """Les clés de langue qui manquent et qui font masquer des groupes ou des sons (aide au diagnostic).
    Language keys that are missing and cause groups or sounds to be hidden (diagnostic aid).

    Un groupe ne contenant aucun son n'est pas signalé (il serait masqué de toute façon).
    """
    missing: list[str] = []

    def visit(group: ResourceGroup, is_root: bool) -> bool:
        """Parcourt le groupe ; renvoie True s'il contient au moins un son (à n'importe quelle profondeur)."""
        inner: list[str] = []
        has_sound = False
        for child in group.children:
            if isinstance(child, ResourceGroup):
                has_sound |= visit(child, False)
            else:
                has_sound = True
                if _sound_label(lang, child) is None:
                    inner.append(_sound_text_key(child))
        if has_sound and not is_root and _group_title(lang, group) is None:
            missing.append(".".join(group.path) + "._name")
        missing.extend(inner)
        return has_sound

    visit(table.tree(top), True)
    return missing