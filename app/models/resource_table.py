"""Table des ressources moddables du jeu (chargée depuis assets/game_resources.json).
Table of the game's moddable resources (loaded from assets/game_resources.json).

Le fichier JSON est LA source de vérité : il relie chaque nom de l'interface (ex. le niveau 3,
la musique du menu…) au fichier du jeu à remplacer. Sa structure :

    "levels": {"3": "data/level06/level.ngn", ...}                 → catégorie ("levels",), clé "3"
    "bgm": {"levels": {"1": "audio/fullhouse.wav"}, "others": {…}} → catégorie ("bgm", "levels"), clé "1"

Les dictionnaires imbriqués forment les dossiers (catégories) ; les textes sont les ressources.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.app_paths import resource_path

RESOURCES_FILE = "assets/game_resources.json"
# Extension du fichier QUE L'UTILISATEUR FOURNIT, quand elle diffère de celle du fichier du jeu.
# Les cinématiques du jeu sont des vidéos MPG cachées derrière l'extension .dll : l'utilisateur fournit
# un .mpg, et l'appli l'installe sous le nom .dll attendu (le renommage se fait à l'installation).
UPLOAD_EXTENSIONS = {"cutscenes": ".mpg", "screens/loading_levels": ".bmp"}

# Catégories présentes dans le JSON mais pas proposées dans l'interface (aucune pour l'instant).
HIDDEN_CATEGORIES: set[str] = set()

# Durée maximale (en secondes) d'un fichier audio fourni, par type de ressource.
# Les musiques d'origine durent de 10 s à 3 min 16 s : 5 minutes laissent de la marge sans alourdir le jeu.
AUDIO_MAX_SECONDS = {"bgm": 300.0}


@dataclass(frozen=True)
class TexturePatchRule:
    """Une ressource « PATCH » ne remplace pas un fichier du jeu : elle remplace UNE TEXTURE à l'intérieur de NGN.

    Exemple : l'écran de chargement d'un niveau est la texture `tex37` (BMP 800x600, 24 bits) de DEUX NGN :
    celui du dossier gfx (le chemin de la ressource elle-même) et celui du niveau (catégorie `levels`, même clé).
    """

    texture: str                 # nom de la texture à remplacer dans chaque NGN (ex. "tex37")
    width: int                   # format exigé du BMP fourni = celui de la texture d'origine
    height: int
    bits: int
    also: tuple[str, ...] = ()   # autres catégories dont la MÊME clé désigne un NGN à modifier aussi


PATCH_RULES = {"screens/loading_levels": TexturePatchRule("tex37", 800, 600, 24, also=("levels",))}

@dataclass(frozen=True, order=True)
class ResourceId:
    """Identifiant d'une ressource : sa catégorie et sa clé dans game_resources.json.
    Identifier of a resource: its category and its key in game_resources.json.

    `category` est le chemin de dossiers séparé par "/" : "levels", "screens", "bgm/levels"…
    """

    category: str
    key: str

    @property
    def top_category(self) -> str:
        """Première partie de la catégorie ("bgm/levels" → "bgm"). / First part of the category."""
        return self.category.split("/")[0]

@dataclass(frozen=True)
class Resource:
    """Un fichier du jeu pouvant être remplacé par un mod. / A game file a mod can replace."""

    category: tuple[str, ...]  # chemin de dossiers dans le JSON, ex. ("bgm", "levels")
    key: str                   # nom de la ressource dans le JSON, ex. "3" ou "menus"
    game_path: Path            # chemin du fichier, relatif à la racine du jeu
    icon: str | bool | None = None  # icône PROPRE à cette ressource (chemin) ; False = aucune ; None = celle du groupe

    @property
    def id(self) -> ResourceId:
        return ResourceId("/".join(self.category), self.key)

    @property
    def extension(self) -> str:
        """Extension du fichier que l'utilisateur fournit, en minuscules (ex. ".ngn", ".bmp", ".mpg").
        C'est celle du fichier du jeu, sauf exception (UPLOAD_EXTENSIONS : cinématiques .mpg → .dll).
        """
        category = "/".join(self.category)
        return UPLOAD_EXTENSIONS.get(category) or UPLOAD_EXTENSIONS.get(self.category[0], self.game_path.suffix.lower())

    @property
    def max_seconds(self) -> float | None:
        """Durée audio maximale autorisée pour le fichier fourni (None : pas de limite). / Max audio length."""
        return AUDIO_MAX_SECONDS.get(self.category[0])

    @property
    def patch_rule(self) -> TexturePatchRule | None:
        """Règle de patch de texture de cette catégorie, ou None si c'est une ressource « fichier entier »."""
        return PATCH_RULES.get("/".join(self.category))

    @property
    def is_patch(self) -> bool:
        return self.patch_rule is not None

    @property
    def patch_targets(self) -> list[ResourceId]:
        """Ressources dont le FICHIER DU JEU doit être modifié (pour un patch : le sien + ceux de `also`)."""
        rule = self.patch_rule
        if rule is None:
            return [self.id]
        return [self.id] + [ResourceId(category, self.key) for category in rule.also]

    @property
    def archive_member(self) -> str:
        """Nom du fichier DANS l'archive d'un mod. / File name INSIDE a mod archive.

        Les niveaux gardent leur nom historique (levels/level4.ngn : compatibilité avec les anciens mods) ;
        les autres catégories utilisent <catégorie>/<clé><extension> (ex. screens/loading.ngn).
        """
        if self.category == ("levels",):
            return f"levels/level{self.key}.ngn"
        return f"{'/'.join(self.category)}/{self.key}{self.extension}"

    @property
    def vanilla_path(self) -> Path:
        """Où est rangée la sauvegarde du fichier d'origine, relativement à mods/_vanilla.
        Where the original file's backup is kept, relative to mods/_vanilla.

        Dossiers = catégories du JSON ; nom = clé + extension d'origine
        (ex. levels/3.ngn, bgm/others/menus.wav).
        """
        return Path(*self.category) / f"{self.key}{self.game_path.suffix}"

@dataclass
class ResourceGroup:
    """Un « dossier » du JSON de ressources : son chemin, son icône (optionnelle) et son contenu."""

    path: tuple[str, ...]                      # ex. ("sfx", "characters", "buzz")
    icon: str | None                           # valeur de "_icon" (chemin relatif de l'icône), ou None
    children: list["ResourceGroup | Resource"] = field(default_factory=list)

class ResourceTable:
    """Accès aux ressources par catégorie et par clé. / Access to resources by category and key."""

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data
        self._resources: dict[tuple[tuple[str, ...], str], Resource] = {}
        self._icons: dict[tuple[str, ...], str] = {}  # catégorie → chemin de l'icône du groupe (clé "_icon")
        self._walk(data, ())

    def _walk(self, node: dict[str, Any], category: tuple[str, ...]) -> None:
        """Parcourt le JSON. Une valeur peut être :
          - un texte                         → une ressource (le chemin du fichier du jeu) ;
          - un objet avec "_path"            → une ressource avec métadonnées : {"_path": "...", "_icon": "..."} ;
          - tout autre objet                 → un sous-dossier (groupe) ;
        et les clés commençant par « _ » sont des métadonnées (ex. "_icon" : l'icône du groupe).
        """
        for key, value in node.items():
            if key.startswith("_"):  # métadonnées d'un groupe (ex. "_icon"), pas une ressource
                if key == "_icon" and isinstance(value, str):
                    self._icons[category] = value
                continue
            if isinstance(value, dict) and isinstance(value.get("_path"), str):
                self._add(category, key, value["_path"], value.get("_icon"))
            elif isinstance(value, dict):
                self._walk(value, category + (key,))  # un sous-objet = un sous-dossier
            elif isinstance(value, str):
                self._add(category, key, value, None)

    def _add(self, category: tuple[str, ...], key: str, path_text: str, icon: object) -> None:
        """Enregistre une ressource après avoir vérifié son chemin. / Register a resource after checking its path."""
        game_path = Path(path_text)
        if game_path.is_absolute() or ".." in game_path.parts:
            raise ValueError(f"Chemin de ressource non autorisé dans {RESOURCES_FILE} : {path_text!r}")
        own_icon = icon if isinstance(icon, str) or icon is False else None  # texte = icône ; false = aucune ; sinon héritée
        self._resources[(category, key)] = Resource(category, key, game_path, own_icon)

    @classmethod
    def load(cls) -> "ResourceTable":
        """Lit assets/game_resources.json. / Read assets/game_resources.json."""
        with open(resource_path(RESOURCES_FILE), encoding="utf-8") as file:
            return cls(json.load(file))

    def get(self, category: tuple[str, ...], key: str) -> Resource | None:
        """Ressource d'une catégorie, ou None. / A category's resource, or None."""
        return self._resources.get((category, key))

    def by_id(self, resource_id: ResourceId) -> Resource | None:
        """Ressource correspondant à un identifiant, ou None. / Resource for an identifier, or None."""
        return self._resources.get((tuple(resource_id.category.split("/")), resource_id.key))

    def in_category(self, category: str) -> list[Resource]:
        """Ressources d'une catégorie, dans l'ordre du JSON (niveaux : par numéro).
        A category's resources, in JSON order (levels: by number).
        """
        wanted = tuple(category.split("/"))
        found = [r for (cat, _key), r in self._resources.items() if cat == wanted]
        return sorted(found, key=lambda r: int(r.key)) if category == "levels" else found

    def tree(self, top: str) -> "ResourceGroup":
        """Arbre des groupes et ressources d'un type, dans l'ordre du JSON (ex. "sfx").
        Tree of groups and resources of a type, in JSON order.
        """
        def build(node: dict[str, Any], path: tuple[str, ...]) -> ResourceGroup:
            group = ResourceGroup(path, self._icons.get(path))
            for key, value in node.items():
                if key.startswith("_"):
                    continue
                is_resource_object = isinstance(value, dict) and isinstance(value.get("_path"), str)
                if isinstance(value, dict) and not is_resource_object:
                    group.children.append(build(value, path + (key,)))
                elif (path, key) in self._resources:
                    group.children.append(self._resources[(path, key)])
            return group

        return build(self._data.get(top, {}), (top,))

    def in_group(self, top: str) -> list[Resource]:
        """Ressources d'un TYPE (première partie de la catégorie : "bgm" → bgm/levels + bgm/others),
        dans l'ordre du JSON (niveaux : par numéro), sans les catégories masquées.
        """
        found = [r for (cat, _key), r in self._resources.items()
                 if cat[0] == top and "/".join(cat) not in HIDDEN_CATEGORIES]
        return sorted(found, key=lambda r: int(r.key)) if top == "levels" else found

    # ----------------------------------------------------------------- niveaux

    @property
    def level_numbers(self) -> list[int]:
        """Numéros des niveaux connus, triés. / Known level numbers, sorted."""
        return sorted(int(key) for (category, key) in self._resources if category == ("levels",))

    def has_level(self, number: int) -> bool:
        return self.get(("levels",), str(number)) is not None

    def level(self, number: int) -> Resource:
        """Fichier NGN d'un niveau. / A level's NGN file."""
        resource = self.get(("levels",), str(number))
        if resource is None:
            raise KeyError(number)
        return resource


@lru_cache(maxsize=1)
def get_resources() -> ResourceTable:
    """Table chargée une seule fois. / Table, loaded once."""
    return ResourceTable.load()
