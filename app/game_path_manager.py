"""Chemin d'installation du jeu. / Game installation path."""
from __future__ import annotations

from pathlib import Path

from app.event_bus import EventBus, Events
from app.models.game_executable import EXE_NAME, detect_exe_language
from app.models.resource_table import set_game_language
from app.preferences import Preferences


class GamePath_Manager:
    """Valide et mémorise le dossier d'installation du jeu, et la langue de son exécutable.
    Validates and stores the game installation folder, and the language of its executable.

    Le dossier attendu est le PARENT DIRECT du sous-dossier « data » (toy2.exe est dedans).
    La langue de l'exécutable (« fr_FR », « en_US »…) est mémorisée dans les préférences : elle détermine quel
    fichier de textes du jeu (assets/game/texts/<langue>.json) s'applique, et le nom de certains fichiers du jeu
    (voir `lang_path` dans assets/game/). Elle est revérifiée au lancement, car l'exécutable a pu être remplacé.
    """

    PREF_KEY = "game_path"
    EXE_LANGUAGE_KEY = "game_exe_language"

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
        self._refresh_exe_language()  # avant de publier : les vues qui réagissent trouvent déjà la bonne langue
        self._bus.publish(Events.GAME_PATH_CHANGED)
        return True