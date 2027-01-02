"""Les scripts .asi dans le dossier du jeu : chargeur, installation, activation, désactivation. / .asi scripts in the game folder.

    <jeu>/scripts/ModManagerLoader.asi        le script « mère » (seuls les .asi directement dans scripts/ sont chargés par le jeu)
    <jeu>/scripts/modmanager/                 les scripts des mods ACTIFS (chargés par ModManagerLoader.asi)
    <jeu>/scripts/modmanager/_disabled/       les scripts des mods installés mais inactifs (ignorés par le chargeur)

Activer un mod = déplacer son script de _disabled/ vers modmanager/ ; le désactiver = le remettre dans _disabled/.
Un déplacement dans le même volume est un simple renommage.
"""
from __future__ import annotations

import os
from pathlib import Path

from app.app_paths import resource_path
from app.models.errors import ModError
from app.models.file_hash import file_md5

SCRIPTS_DIR = "scripts"
LOADER_NAME = "ModManagerLoader.asi"
LOADER_SOURCE = "assets/others/ModManagerLoader.asi"   # la copie livrée avec le gestionnaire (référence)
ENABLED_DIR = "modmanager"
DISABLED_DIR = "_disabled"


def _enabled(game: Path) -> Path:
    return game / SCRIPTS_DIR / ENABLED_DIR


def _disabled(game: Path) -> Path:
    return _enabled(game) / DISABLED_DIR


def ensure_loader(game: Path) -> str:
    """Vérifie que le script « mère » est bien installé et à jour, et le (re)crée sinon. / Check, and (re)create the loader.

    Il est comparé par MD5 à la copie livrée avec le gestionnaire : absent ou différent (supprimé, remplacé…) → réécrit.
    Crée aussi les dossiers scripts/modmanager/ et scripts/modmanager/_disabled/.
    Renvoie « ok » (déjà bon), « created » ou « updated ».
    """
    reference = resource_path(LOADER_SOURCE)
    if not reference.is_file():
        raise ModError("errors.loader_missing", path=str(reference))
    try:
        _disabled(game).mkdir(parents=True, exist_ok=True)
    except OSError as err:
        raise ModError("errors.write_failed", path=str(_disabled(game)), reason=str(err)) from err
    target = game / SCRIPTS_DIR / LOADER_NAME
    existed = target.is_file()
    if existed and file_md5(target) == file_md5(reference):
        return "ok"
    temporary = target.with_name(LOADER_NAME + ".tmp")
    try:
        temporary.write_bytes(reference.read_bytes())
        os.replace(temporary, target)
    except OSError as err:   # par exemple : le jeu tourne et le script est verrouillé
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise ModError("errors.write_failed", path=str(target), reason=str(err)) from err
    return "updated" if existed else "created"


def script_state(game: Path, name: str) -> str | None:
    """« enabled », « disabled » ou None si ce script n'est pas installé. / Where a script currently is."""
    if (_enabled(game) / name).is_file():
        return "enabled"
    if (_disabled(game) / name).is_file():
        return "disabled"
    return None


def install_disabled(game: Path, name: str, data: bytes) -> None:
    """Dépose un script dans _disabled/ (création d'un mod, ou premier usage d'un mod importé). Remplace une ancienne version."""
    ensure_loader(game)
    folder = _enabled(game) if script_state(game, name) == "enabled" else _disabled(game)   # un mod actif reste actif
    temporary = folder / (name + ".tmp")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, folder / name)
    except OSError as err:
        raise ModError("errors.write_failed", path=str(folder / name), reason=str(err)) from err


def enable(game: Path, name: str) -> None:
    """Active un script installé : _disabled/ → modmanager/. / Move a script to the active folder."""
    _move(game, name, _disabled(game), _enabled(game))


def disable(game: Path, name: str) -> None:
    """Désactive un script : modmanager/ → _disabled/. / Move a script to the disabled folder."""
    _move(game, name, _enabled(game), _disabled(game))


def remove(game: Path, name: str) -> None:
    """Supprime un script, où qu'il soit (suppression du mod). / Delete a script wherever it is."""
    for folder in (_enabled(game), _disabled(game)):
        try:
            (folder / name).unlink(missing_ok=True)
        except OSError as err:
            raise ModError("errors.write_failed", path=str(folder / name), reason=str(err)) from err


def _move(game: Path, name: str, source: Path, destination: Path) -> None:
    if not (source / name).is_file():
        if (destination / name).is_file():
            return                          # déjà dans l'état voulu
        raise ModError("errors.asi_script_missing", name=name)
    try:
        destination.mkdir(parents=True, exist_ok=True)
        os.replace(source / name, destination / name)
    except OSError as err:
        raise ModError("errors.write_failed", path=str(destination / name), reason=str(err)) from err