"""Traductions par clés en dot-notation, et langue préférée. / Dot-notation translations and preferred language."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from app.app_paths import resource_path
from app.event_bus import EventBus, Events
from app.preferences import Preferences

DEFAULT_LANGUAGE = "en_GB"  # langue par défaut de l'appli (avant tout choix) et texte de secours
# Format d'un code de langue : langue ISO 639 + "_" + pays ISO 3166 (fr_FR, en_GB, zh_CN)
# ou région numérique UN M.49 (es_419 = espagnol d'Amérique latine). Sert aussi de nom de
# dossier : le format strict évite toute injection de chemin.
LANGUAGE_CODE_RE = re.compile(r"^[A-Za-z]{2,3}_(?:[A-Za-z]{2,4}|[0-9]{3})$")
# Anciens codes → code normalisé (les premiers mods utilisaient en_UK ; la norme est en_GB).
LANGUAGE_ALIASES = {"en_UK": "en_GB"}

LANG_DIR = "lang"
INFO_FILE = "info"  # le fichier qui décrit la langue (clé _meta.language_name) : sa présence « déclare » une langue

# Une langue = un DOSSIER lang/<code>/ de petits fichiers JSON (certains dans le sous-dossier game/). Les CLÉS DES TEXTES
# ne changent pas (« mod_list.enable » reste « mod_list.enable ») : seul leur rangement dans des fichiers change.
#   fichier (chemin relatif au dossier de la langue, sans .json) → chemin de clé dont il contient la VALEUR :
#       "about" → "about"   « le fichier about.json contient la valeur de la clé about »
#       "game/sfx/characters" → "sfx.characters"   « …la valeur de sfx.characters » (clé en deux morceaux)
#   None → le fichier contient directement plusieurs clés de la racine.
# Le fichier game/texts.json n'est pas encore utilisé : il est volontairement absent de ce tableau.
# Pour ajouter un fichier de textes : l'inscrire ici (et, si c'est un fichier « à la racine », ses clés dans ROOT_KEYS).
LANG_FILES: dict[str, str | None] = {
    "about": "about",
    "audio": None,
    "create_mod": "create_mod",
    "crop": "crop",
    "errors": "errors",
    "game/cutscenes": "cutscenes",
    "game/musics": "musics",
    "game/screens": "screens",
    "game/sfx/characters": "sfx.characters",
    "game/sfx/enemies": "sfx.enemies",
    "game/sfx/interface": "sfx.interface",
    "game/sfx/levels": "sfx.levels",
    "help": "help",
    "image_viewer": "image_viewer",
    "info": None,
    "levels": "levels",
    "mod_list": "mod_list",
    "resources": None,
    "settings": "settings",
}
# Pour les fichiers « à la racine » : quelle clé se trouve dans quel fichier (évite d'ouvrir les trois pour rien).
ROOT_KEYS: dict[str, str] = {
    "sfx_panel": "audio", "player": "audio", "audio_panel": "audio",
    "_meta": "info", "app_data": "info", "common": "info",
    "resource_types": "resources", "resource_item": "resources", "resource_groups": "resources",
}
ROOT_FILES = tuple(stem for stem, key_path in LANG_FILES.items() if key_path is None)
FILE_OF_KEY_PATH = {key_path: stem for stem, key_path in LANG_FILES.items() if key_path is not None}
MAX_PREFIX_PARTS = max(len(key_path.split(".")) for key_path in FILE_OF_KEY_PATH)


def normalize_language_code(code: str) -> str:
    """Remplace un ancien code par le code normalisé. / Replace a legacy code by the standard one."""
    return LANGUAGE_ALIASES.get(code, code)


def base_language(code: str) -> str:
    """"es_419" → "es". / Language part of a code."""
    return code.split("_")[0].lower()


class LanguageTexts:
    """Les textes d'UNE langue, rangés dans les fichiers JSON d'un dossier. / One language's texts, in a folder of JSON files.

    Chaque fichier n'est lu qu'au PREMIER besoin, puis gardé en mémoire : l'onglet « Effets sonores »
    (quatre petits fichiers) n'est lu que si on l'ouvre, et au démarrage on ne lit que le strict nécessaire.
    """

    def __init__(self, folder: Path | None) -> None:
        self._folder = folder
        self._files: dict[str, Any] = {}        # nom de fichier (sans .json) → contenu déjà lu
        self._extra_roots: dict[str, str] = {}  # clés de racine imprévues déjà repérées → fichier

    @property
    def loaded_files(self) -> list[str]:
        """Les fichiers déjà lus (utile pour vérifier le chargement à la demande). / Files already read."""
        return sorted(self._files)

    def _load(self, stem: str) -> Any:
        if stem not in self._files:
            data: Any = {}
            if self._folder is not None:
                try:
                    with open(self._folder / f"{stem}.json", encoding="utf-8") as file:
                        data = json.load(file)
                except (OSError, ValueError):
                    data = {}  # fichier absent ou mal formé : comme s'il était vide (jamais de plantage)
            self._files[stem] = data
        return self._files[stem]

    def _locate(self, parts: list[str]) -> tuple[str | None, int]:
        """(fichier qui contient cette clé, nombre de morceaux de la clé que le fichier « contient déjà »).
        Le fichier game/sfx/characters (qui contient la valeur de « sfx.characters ») absorbe 2 morceaux.
        """
        for size in range(min(len(parts), MAX_PREFIX_PARTS), 0, -1):  # on essaie d'abord le chemin le plus long
            prefix = ".".join(parts[:size])
            if prefix in FILE_OF_KEY_PATH:
                return FILE_OF_KEY_PATH[prefix], size
        root_key = parts[0]
        if root_key in ROOT_KEYS:
            return ROOT_KEYS[root_key], 0
        if root_key not in self._extra_roots:      # clé inconnue du tableau : on regarde dans les fichiers « à la racine »
            for stem in ROOT_FILES:
                content = self._load(stem)
                if isinstance(content, dict) and root_key in content:
                    self._extra_roots[root_key] = stem
                    break
        return self._extra_roots.get(root_key), 0

    def lookup(self, key: str) -> str | None:
        """Le texte de la clé (« mod_list.enable »), ou None s'il n'existe pas. / The text for a key, or None."""
        parts = key.split(".")
        stem, consumed = self._locate(parts)
        if stem is None:
            return None
        node: Any = self._load(stem)
        for part in parts[consumed:]:
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return None
        return node if isinstance(node, str) else None

    def to_dict(self) -> dict[str, Any]:
        """Tout l'arbre de textes réassemblé (comme l'ancien fichier unique). Pour les outils et les tests."""
        tree: dict[str, Any] = {}
        for stem, key_path in LANG_FILES.items():
            content = self._load(stem)
            if not isinstance(content, dict) or not content:
                continue
            if key_path is None:
                tree.update(content)
                continue
            *parents, last = key_path.split(".")
            node = tree
            for parent in parents:
                node = node.setdefault(parent, {})
            node[last] = content
        return tree


class LanguageManager:
    """Retrouve les textes par clé (ex. "mod_list.enable") dans les dossiers lang/<code>/.
    Looks texts up by key in the lang/<code>/ folders.

    Pour ajouter une langue : créer un dossier lang/<code>/ (ex. lang/de_DE/) avec ses fichiers JSON, dont
    info.json qui contient {"_meta": {"language_name": "Deutsch"}} — elle apparaît automatiquement dans l'appli.
    To add a language: create a lang/<code>/ folder — it shows up automatically.

    La langue PRÉFÉRÉE (préférence "language") est utilisée au lancement pour l'interface
    et comme langue par défaut des nouveaux mods.
    """

    PREF_KEY = "language"

    def __init__(self, preferences: Preferences, bus: EventBus) -> None:
        self._prefs = preferences
        self._bus = bus
        self._available = self._scan_languages()
        self._fallback = self._texts_for(DEFAULT_LANGUAGE)  # texte de secours si une clé manque ailleurs
        self.language = self.preferred_language  # langue actuelle de l'interface
        self._translations = self._texts_for(self.language)
        self._missing_reported: set[str] = set()  # clés déjà signalées (une seule alerte par clé)
        self._other_languages: dict[str, LanguageTexts] = {}  # textes des AUTRES langues, lus à la demande

    # ------------------------------------------------------------- langues

    @staticmethod
    def _texts_for(code: str) -> LanguageTexts:
        folder = resource_path(LANG_DIR) / code
        return LanguageTexts(folder if folder.is_dir() else None)

    def _scan_languages(self) -> dict[str, str]:
        """Langues disponibles : code → nom affiché. Une langue est un dossier contenant info.json.
        Available languages: code → display name. A language is a folder containing info.json.
        """
        languages: dict[str, str] = {}
        try:
            folders = sorted(path for path in resource_path(LANG_DIR).iterdir() if path.is_dir())
        except OSError:
            return languages
        for folder in folders:
            if not LANGUAGE_CODE_RE.match(folder.name) or not (folder / f"{INFO_FILE}.json").is_file():
                continue
            name = LanguageTexts(folder).lookup("_meta.language_name")  # on ne lit que info.json
            languages[folder.name] = str(name or folder.name)
        return languages

    def available_languages(self) -> list[tuple[str, str]]:
        """[(code, nom affiché), …]. / [(code, display name), …]."""
        return list(self._available.items())

    def language_name(self, code: str) -> str:
        """Nom affiché d'une langue (le code si inconnue). / Display name (code if unknown)."""
        return self._available.get(code, code)

    @property
    def preferred_language(self) -> str:
        """Langue préférée (anglais britannique si non définie ou introuvable)."""
        code = normalize_language_code(str(self._prefs.get(self.PREF_KEY, DEFAULT_LANGUAGE)))
        return code if code in self._available else DEFAULT_LANGUAGE

    def set_preferred_language(self, code: str) -> None:
        """Change la langue : mémorisée, appliquée tout de suite, et publiée aux vues.
        Change the language: stored, applied immediately, and published to the views.

        La langue sert à la fois pour l'interface et comme langue par défaut des nouveaux mods.
        """
        if code in self._available:
            self._prefs.set(self.PREF_KEY, code)
            self.language = code
            self._translations = self._texts_for(code)  # aucun fichier n'est lu ici : ils le seront au fil des besoins
            self._bus.publish(Events.LANGUAGE_CHANGED)

    # ---------------------------------------------------------- traductions

    def t(self, key: str, **params: Any) -> str:
        """Traduit une clé, avec paramètres {nom} facultatifs.
        Translate a key, with optional {name} parameters.

        Clé absente de la langue courante → texte anglais de secours ; absente partout →
        la clé elle-même (une traduction manquante se voit à l'écran sans faire planter l'appli).
        """
        text = self._translations.lookup(key)
        if text is None:
            text = self._fallback.lookup(key)
        if text is None:
            if key not in self._missing_reported:  # aide au diagnostic : on dit QUELLE clé manque
                self._missing_reported.add(key)
                print(f"[langue] clé de traduction introuvable : {key}", file=sys.stderr)
            return key
        return text.format(**params) if params else text

    def has(self, key: str) -> bool:
        """Cette clé existe-t-elle (langue courante ou langue de secours) ? / Does this key exist?"""
        return self._translations.lookup(key) is not None or self._fallback.lookup(key) is not None

    def text_in(self, code: str, key: str) -> str | None:
        """Le texte d'une clé dans une AUTRE langue que celle de l'interface (None si la langue ou la clé n'existe pas).
        Text of a key in ANOTHER language than the interface's (None if the language or the key does not exist).

        Sert à afficher ce que dit un .wav dans sa langue (ex. une réplique française dans un jeu américain).
        Aucun texte de secours : un texte absent doit rester absent, pour que l'appelant le sache.
        """
        if code not in self._available:
            return None
        if code == self.language:
            return self._translations.lookup(key)
        if code not in self._other_languages:
            self._other_languages[code] = self._texts_for(code)
        return self._other_languages[code].lookup(key)

    def level_label(self, number: int) -> str:
        """Libellé d'un niveau, ex. "4. Le chantier". / Level label."""
        return f"{number}. {self.t(f'levels.{number}')}"