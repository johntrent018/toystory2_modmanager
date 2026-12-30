"""Contrôleur de l'onglet « Paramètres ». / Controller for the settings tab."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from app.game_path_manager import GamePath_Manager, same_path
from app.game_path_manager import GamePath_Manager
from app.language_manager import LanguageManager

@dataclass(frozen=True)
class PathChoice:
    """Un chemin proposé dans la liste des dossiers de jeu (favori ou récent). / A path offered in the folders list."""

    text: str                # le chemin
    favorite: bool           # est-il dans les favoris ?
    exists: bool             # le dossier existe-t-il encore (et contient-il « data ») ?
    edition: str | None      # édition de son toy2.exe (« fr_FR »…), None si inconnue ou introuvable

class SettingsController:
    """Expose les réglages à la vue. / Exposes the settings to the view."""

    def __init__(self, game_path_manager: GamePath_Manager, lang: LanguageManager) -> None:
        self._game_path_manager = game_path_manager
        self._lang = lang

    def game_path_text(self) -> str:
        """Chemin du jeu enregistré (peut être vide). / Stored game path (may be empty)."""
        return self._game_path_manager.get_stored_text()

    def is_game_path_valid(self) -> bool:
        """Le chemin enregistré est-il valide ? / Is the stored path valid?"""
        return self._game_path_manager.is_valid()

    def game_exe_language(self) -> str | None:
        """Langue de toy2.exe (« fr_FR »…), ou None si elle n'est pas reconnue. / Language of toy2.exe, or None."""
        return self._game_path_manager.exe_language

    def set_game_path(self, folder: str) -> str | None:
        """Enregistre le dossier du jeu. / Store the game folder.

        Returns:
            None si accepté, sinon le message d'erreur traduit.
        """
        if self._game_path_manager.set_path(folder):
            return None
        return self._lang.t("settings.game_path.invalid_selection")

    # ----------------------------------------------------- favoris et récents

    def path_choices(self) -> list[PathChoice]:
        """Les chemins proposés : d'abord les favoris, puis les récents qui n'en font pas partie. / Favourites, then recents."""
        manager = self._game_path_manager
        favorites = manager.favorites()
        recents = [path for path in manager.recents() if not manager.is_favorite(path)]
        return [self._choice(path, True) for path in favorites] + [self._choice(path, False) for path in recents]

    def _choice(self, text: str, favorite: bool) -> PathChoice:
        exists = GamePath_Manager.is_valid_game_folder(Path(text))
        return PathChoice(text, favorite, exists, self._game_path_manager.exe_language_of(text) if exists else None)

    def current_choice_index(self, choices: list[PathChoice]) -> int:
        """Position du chemin du jeu actuel dans `choices` (-1 s'il n'y est pas). / Index of the current path in `choices`."""
        current = self.game_path_text()
        return next((i for i, choice in enumerate(choices) if same_path(choice.text, current)), -1)

    def is_current_favorite(self) -> bool:
        """Le chemin du jeu actuel est-il un favori ? / Is the current game path a favourite?"""
        return self._game_path_manager.is_favorite(self.game_path_text())

    def toggle_current_favorite(self) -> None:
        """Ajoute le chemin du jeu actuel aux favoris, ou l'en retire. / Add or remove the current path from the favourites."""
        text = self.game_path_text()
        if not text:
            return
        if self._game_path_manager.is_favorite(text):
            self._game_path_manager.remove_favorite(text)
        else:
            self._game_path_manager.add_favorite(text)

    def forget_path(self, text: str) -> None:
        """Retire un chemin des favoris et des récents (ex. un dossier qui n'existe plus). / Remove from both lists."""
        self._game_path_manager.forget_path(text)

    # ------------------------------------------------------------------ langue

    def language_choices(self) -> list[tuple[str, str]]:
        """Langues disponibles : [(code, nom affiché), …]. / Available languages."""
        return self._lang.available_languages()

    def preferred_language(self) -> str:
        """Code de la langue préférée. / Preferred language code."""
        return self._lang.preferred_language

    def set_preferred_language(self, code: str) -> None:
        """Change la langue : interface (immédiat) + langue par défaut des nouveaux mods."""
        self._lang.set_preferred_language(code)
