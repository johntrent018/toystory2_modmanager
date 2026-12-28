"""Table des ressources moddables du jeu (chargée depuis le dossier assets/game/).
Table of the game's moddable resources (loaded from the assets/game/ folder).

Les fichiers JSON de assets/game/ sont LA source de vérité : ils relient chaque nom de l'interface (ex. le niveau 3,
la musique du menu…) au fichier du jeu à remplacer. Rangement (même structure que lang/<langue>/game/) :

    assets/game/levels.json       →  {"3": "data/level06/level.ngn", ...}
    assets/game/musics.json        →  {"levels": {"1": "audio/fullhouse.wav"}, "others": {…}}
    assets/game/screens.json      →  {"misc": {…}, "loading_levels": {…}}
    assets/game/cutscenes.json    →  {"intro": {…}, "movie_bits": {…}}
    assets/game/sfx/<groupe>.json →  un fichier par grand groupe d'effets sonores
                                     (interface.json, characters.json, enemies.json, levels.json…)

Ces fichiers sont réassemblés en UN SEUL arbre, dont les clés de premier niveau sont les TYPES de ressources
(levels, musics, screens, cutscenes, sfx) :

    "levels": {"3": "data/level06/level.ngn", ...}                  → catégorie ("levels",), clé "3"
    "musics": {"levels": {"1": "audio/fullhouse.wav"}, "others": {…}}  → catégorie ("musics", "levels"), clé "1"

Les dictionnaires imbriqués forment les dossiers (catégories) ; les textes sont les ressources.
(Le dossier assets/game/texts/ n'est pas encore utilisé.)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.app_paths import resource_path

GAME_DIR = "assets/game"

# Type de ressources → fichier(s) de assets/game/ qui le décrivent. Si plusieurs noms sont donnés, le premier qui
# existe est utilisé (musics.json ou musics.json : les deux écritures sont acceptées). Ajouter un type = ajouter une ligne.
GAME_FILES: dict[str, tuple[str, ...]] = {
    "levels": ("levels.json",),
    "musics": ("musics.json", "musics.json"),
    "screens": ("screens.json",),
    "cutscenes": ("cutscenes.json",),
}

SFX_FOLDER = "sfx"   # assets/game/sfx/<groupe>.json : les effets sonores sont trop nombreux pour un seul fichier

# Grands groupes d'effets sonores, dans l'ordre d'affichage. Un fichier sfx/<nom>.json absent de cette liste
# est ajouté ensuite (ordre alphabétique) : ajouter un groupe = déposer un fichier, sans toucher au code.
SFX_ORDER = ("interface", "characters", "enemies", "levels")


def _read_json_object(path: Path) -> dict[str, Any]:
    """Contenu d'un fichier JSON (un objet). Erreur claire si le fichier est invalide. / A JSON object file."""
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError) as err:
        raise ValueError(f"Impossible de lire {path} : {err}") from err
    if not isinstance(data, dict):
        raise ValueError(f"{path} doit contenir un objet JSON")
    return data


def assemble_game_data(root: Path) -> dict[str, Any]:
    """Réassemble les fichiers de assets/game/ en un seul arbre {"levels": …, "musics": …, "sfx": {…}, …}.
    Un dossier ou un fichier absent est simplement ignoré. / A missing folder or file is simply ignored.
    """
    data: dict[str, Any] = {}
    for resource_type, file_names in GAME_FILES.items():
        path = next((root / name for name in file_names if (root / name).is_file()), None)
        if path is not None:
            data[resource_type] = _read_json_object(path)
    sfx_folder = root / SFX_FOLDER
    if sfx_folder.is_dir():
        files = {path.stem: path for path in sfx_folder.glob("*.json") if not path.stem.startswith("_")}
        ordered = [name for name in SFX_ORDER if name in files] + sorted(name for name in files if name not in SFX_ORDER)
        data["sfx"] = {name: _read_json_object(files[name]) for name in ordered}
    return data


UPLOAD_EXTENSIONS = {"cutscenes": ".mpg", "screens/loading_levels": ".bmp"}

# Catégories présentes dans le JSON mais pas proposées dans l'interface (aucune pour l'instant).
HIDDEN_CATEGORIES: set[str] = set()

# Durée maximale (en secondes) d'un fichier audio fourni, par type de ressource.
# Les musiques d'origine durent de 10 s à 3 min 16 s : 5 minutes laissent de la marge sans alourdir le jeu.
AUDIO_MAX_SECONDS = {"musics": 300.0}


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
    """Identifiant d'une ressource : sa catégorie et sa clé dans les fichiers de assets/game/.
    Identifier of a resource: its category and its key in the assets/game/ files.

    `category` est le chemin de dossiers séparé par "/" : "levels", "screens", "musics/levels"…
    """

    category: str
    key: str

    @property
    def top_category(self) -> str:
        """Première partie de la catégorie ("musics/levels" → "musics"). / First part of the category."""
        return self.category.split("/")[0]


@dataclass(frozen=True)
class Resource:
    """Un fichier du jeu pouvant être remplacé par un mod. / A game file a mod can replace."""

    category: tuple[str, ...]  # chemin de dossiers dans le JSON, ex. ("musics", "levels")
    key: str                   # nom de la ressource dans le JSON, ex. "3" ou "menus"
    game_path: Path            # chemin du fichier, relatif à la racine du jeu
    icon: str | bool | None = None  # icône PROPRE à cette ressource (chemin) ; False = aucune ; None = celle du groupe
    lang_md5: tuple[tuple[str, str], ...] = ()  # (langue, empreinte MD5 du .wav dans cette langue), ex. (("fr_FR", "ab12…"),)

    def languages_for_md5(self, digest: str) -> list[str]:
        """Langues dont l'empreinte MD5 est `digest` (plusieurs si le même .wav sert à plusieurs langues).
        Languages whose MD5 is `digest` (several if the same .wav is shared).
        """
        return [language for language, known in self.lang_md5 if known == digest.lower()]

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
        (ex. levels/3.ngn, musics/others/menus.wav).
        """
        return Path(*self.category) / f"{self.key}{self.game_path.suffix}"


@dataclass
class ResourceGroup:
    """Un « dossier » du JSON de ressources : son chemin, son icône (optionnelle) et son contenu.
    A "folder" of the resources JSON: its path, optional icon and content.
    """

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
                self._add(category, key, value["_path"], value.get("_icon"), value.get("lang_hash_md5"))
            elif isinstance(value, dict):
                self._walk(value, category + (key,))  # un sous-objet = un sous-dossier
            elif isinstance(value, str):
                self._add(category, key, value, None)

    def _add(self, category: tuple[str, ...], key: str, path_text: str, icon: object, lang_hashes: object = None) -> None:
        """Enregistre une ressource après avoir vérifié son chemin. / Register a resource after checking its path.

        `lang_hashes` : l'objet "lang_hash_md5" du JSON ({"fr_FR": "<md5>", …}) ; les entrées invalides sont ignorées.
        """
        game_path = Path(path_text)
        if game_path.is_absolute() or ".." in game_path.parts:
            raise ValueError(f"Chemin de ressource non autorisé dans {GAME_DIR} : {path_text!r}")
        own_icon = icon if isinstance(icon, str) or icon is False else None  # texte = icône ; false = aucune ; sinon héritée
        hashes = tuple((str(language), digest.strip().lower()) for language, digest in lang_hashes.items()
                       if isinstance(digest, str) and digest.strip()) if isinstance(lang_hashes, dict) else ()
        self._resources[(category, key)] = Resource(category, key, game_path, own_icon, hashes)

    @classmethod
    def load(cls) -> "ResourceTable":
        """Lit les fichiers de assets/game/. / Read the files of assets/game/."""
        table = cls(assemble_game_data(resource_path(GAME_DIR)))
        if not table._resources:  # un dossier valide mais « vide » est forcément une erreur : on le dit clairement
            raise ValueError(f"{GAME_DIR} ne contient aucune ressource exploitable")
        return table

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
        """Ressources d'un TYPE (première partie de la catégorie : "musics" → musics/levels + musics/others),
        dans l'ordre du JSON (niveaux : par numéro), sans les catégories masquées.
        Resources of a TYPE, in JSON order (levels: by number), hidden categories excluded.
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