"""Chemin d'installation du jeu. / Game installation path."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from app.event_bus import EventBus, Events
from app.models.game_executable import EXE_NAME, detect_exe_language
from app.models.resource_table import set_game_language
from app.preferences import Preferences

MAX_RECENTS = 10   # nombre de chemins récents gardés


def same_path(first: str, second: str) -> bool:
    """Deux chemins désignent-ils le même dossier (casse et séparateurs ignorés sous Windows) ?"""
    return os.path.normcase(os.path.normpath(first)) == os.path.normcase(os.path.normpath(second))


class GamePath_Manager:
    """Valide et mémorise le dossier d'installation du jeu, et la langue de son exécutable.
    Validates and stores the game installation folder, and the language of its executable.

    Le dossier attendu est le PARENT DIRECT du sous-dossier « data » (toy2.exe est dedans).
    La langue de l'exécutable (« fr_FR », « en_US »…) est mémorisée dans les préférences : elle détermine quel
    fichier de textes du jeu (assets/game/texts/<langue>.json) s'applique, et le nom de certains fichiers du jeu
    (voir `lang_path` dans assets/game/). Elle est revérifiée au lancement, car l'exécutable a pu être remplacé.

    Installations multiples : chaque dossier de jeu est une INSTALLATION (identifiée par `install_id`) qui garde son
    propre état (mods actifs, sauvegardes d'originaux). Les chemins favoris et récents permettent d'en changer vite.
    """

    PREF_KEY = "game_path"
    EXE_LANGUAGE_KEY = "game_exe_language"
    FAVORITES_KEY = "favorite_game_paths"
    RECENTS_KEY = "recent_game_paths"

    def __init__(self, preferences: Preferences, bus: EventBus) -> None:
        self._prefs = preferences
        self._bus = bus
        self._refresh_exe_language()

    @staticmethod
    def is_valid_game_folder(path: Path) -> bool:
        """Un dossier de jeu valide contient un sous-dossier « data ».
        A valid game folder contains a "data" subfolder.
        """
        return path.is_dir() and (path / "data").is_dir()

    def get_stored_text(self) -> str:
        """Chemin tel qu'enregistré (même s'il n'est plus valide). / Stored path as text."""
        return str(self._prefs.get(self.PREF_KEY, ""))

    def get_path(self) -> Path | None:
        """Chemin du jeu s'il est renseigné ET encore valide, sinon None.
        Game path if set AND still valid, otherwise None.

        La validité est revérifiée à chaque appel : le dossier a pu être
        supprimé ou déplacé depuis le dernier lancement.
        """
        text = self.get_stored_text()
        if not text:
            return None
        path = Path(text)
        return path if self.is_valid_game_folder(path) else None

    def is_valid(self) -> bool:
        """Le chemin du jeu est-il utilisable ? / Is the game path usable?"""
        return self.get_path() is not None

    def install_id(self) -> str | None:
        """Identifiant de l'installation courante (None sans dossier de jeu valide). / Current installation identifier.

        Il dérive du chemin du dossier (casse et séparateurs ignorés) : lisible (nom du dossier) et unique (empreinte).
        Déplacer le dossier du jeu en fait donc une NOUVELLE installation, sans mods actifs.
        """
        path = self.get_path()
        if path is None:
            return None
        normalized = os.path.normcase(os.path.realpath(str(path)))
        digest = hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:10]
        name = re.sub(r"[^a-z0-9]+", "-", path.name.lower()).strip("-")[:24] or "jeu"
        return f"{name}-{digest}"

    def exe_path(self) -> Path | None:
        """Chemin de toy2.exe (si le dossier du jeu est valide). / Path of toy2.exe, if the game folder is valid."""
        path = self.get_path()
        return path / EXE_NAME if path is not None else None

    @property
    def exe_language(self) -> str | None:
        """Langue de l'exécutable du jeu (« fr_FR »…), ou None si le dossier est invalide ou l'exécutable non reconnu.
        Language of the game's executable, or None.
        """
        if self.get_path() is None:
            return None
        return str(self._prefs.get(self.EXE_LANGUAGE_KEY, "")) or None

    def exe_language_of(self, folder_text: str) -> str | None:
        """Langue de toy2.exe dans un dossier quelconque (pour afficher les chemins favoris et récents). / Edition of any folder."""
        folder = Path(folder_text)
        return detect_exe_language(folder / EXE_NAME) if self.is_valid_game_folder(folder) else None

    def _refresh_exe_language(self) -> None:
        """Relit la langue de toy2.exe, la mémorise dans les préférences (chaîne vide = non reconnue) et la
        transmet à la table des ressources (certains fichiers du jeu portent un autre nom selon l'édition).
        """
        exe = self.exe_path()
        code = detect_exe_language(exe) if exe is not None else None
        if str(self._prefs.get(self.EXE_LANGUAGE_KEY, "")) != (code or ""):
            self._prefs.set(self.EXE_LANGUAGE_KEY, code or "")
        set_game_language(code)

    def set_path(self, text: str) -> bool:
        """Enregistre un nouveau chemin s'il est valide. / Store a new path if valid.

        Returns:
            True si accepté (événement GAME_PATH_CHANGED publié), False sinon.
        """
        path = Path(text.strip())
        if not self.is_valid_game_folder(path):
            return False
        self._prefs.set(self.PREF_KEY, str(path))
        self._remember_recent(str(path))
        self._refresh_exe_language()  # avant de publier : les vues qui réagissent trouvent déjà la bonne langue
        self._bus.publish(Events.GAME_PATH_CHANGED)
        return True

    # ------------------------------------------------------- favoris et récents

    def _paths(self, key: str) -> list[str]:
        raw = self._prefs.get(key, [])
        return [item for item in raw if isinstance(item, str) and item.strip()] if isinstance(raw, list) else []

    def favorites(self) -> list[str]:
        """Chemins favoris, dans l'ordre d'ajout. / Favourite paths, in the order they were added."""
        return self._paths(self.FAVORITES_KEY)

    def recents(self) -> list[str]:
        """Chemins récents, le plus récent d'abord. / Recent paths, most recent first."""
        return self._paths(self.RECENTS_KEY)

    def is_favorite(self, text: str) -> bool:
        return any(same_path(text, favorite) for favorite in self.favorites())

    def add_favorite(self, text: str) -> None:
        if text.strip() and not self.is_favorite(text):
            self._prefs.set(self.FAVORITES_KEY, self.favorites() + [text])

    def remove_favorite(self, text: str) -> None:
        self._prefs.set(self.FAVORITES_KEY, [p for p in self.favorites() if not same_path(p, text)])

    def _remember_recent(self, text: str) -> None:
        """Place ce chemin en tête des récents (sans doublon, 10 au maximum). / Put the path first in the recents."""
        others = [p for p in self.recents() if not same_path(p, text)]
        self._prefs.set(self.RECENTS_KEY, ([text] + others)[:MAX_RECENTS])

    def forget_path(self, text: str) -> None:
        """Retire ce chemin des favoris ET des récents (le chemin courant reste inchangé). / Remove from both lists."""
        self.remove_favorite(text)
        self._prefs.set(self.RECENTS_KEY, [p for p in self.recents() if not same_path(p, text)])