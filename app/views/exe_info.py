"""Affichage de l'édition (langue) de l'exécutable du jeu : drapeau + texte. / Executable edition display: flag + text."""
from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image, ImageTk

from app.app_paths import resource_path
from app.language_manager import LanguageManager
from app.models.game_executable import ExeVersion, get_version

FLAGS_DIR = "assets/icons/flags"
# Formats essayés, dans cet ordre : PNG et WebP s'affichent sans rien installer ; le SVG demande le module resvg-py.
FLAG_FORMATS = (".png", ".webp", ".svg")
# Noms de fichier essayés (sans tenir compte de la casse) : le digramme du pays (FR), ses variantes (GB → UK), puis le
# code de l'édition (fr_FR).
FLAG_ALTERNATIVES = {"GB": ("UK",), "PL": ("PO",), "SE": ("SV",), "CZ": ("CS",)}

_cache: dict[tuple[str, int], ImageTk.PhotoImage | None] = {}  # garder les images en vie (piège de Tkinter)


def _candidate_names(version: ExeVersion) -> list[str]:
    return [version.flag, *FLAG_ALTERNATIVES.get(version.flag, ()), version.code]


def _candidate_files(version: ExeVersion) -> list[Path]:
    """Les fichiers de drapeau existants pour cette édition, dans l'ordre d'essai."""
    try:
        existing = {(path.stem.lower(), path.suffix.lower()): path for path in resource_path(FLAGS_DIR).iterdir()}
    except OSError:
        return []
    return [existing[(name.lower(), suffix)] for name in _candidate_names(version) for suffix in FLAG_FORMATS
            if (name.lower(), suffix) in existing]


def _render(path: Path, height: int) -> tuple[Image.Image | None, str]:
    """(image à la hauteur voulue, ou None) et la raison de l'échec. SVG : dessiné par resvg-py (s'il est installé)."""
    try:
        if path.suffix.lower() == ".svg":
            try:
                import resvg_py
            except ImportError:
                return None, "le module resvg-py n'est pas installé (pip install resvg-py) ; sinon, fournir un .png"
            data = resvg_py.svg_to_bytes(svg_path=str(path), height=height * 3, skip_system_fonts=True)
            image = Image.open(io.BytesIO(bytes(data)))
        else:
            image = Image.open(path)
        image = image.convert("RGBA")
        width = max(1, round(image.width * height / image.height))
        return image.resize((width, height), Image.Resampling.LANCZOS), ""  # dessiné en grand puis réduit : bords lissés
    except Exception as err:  # noqa: BLE001 — un drapeau illisible ne doit JAMAIS empêcher l'appli de démarrer
        return None, f"{type(err).__name__} : {err}"


def _report_failure(version: ExeVersion, files: list[Path], problems: list[str]) -> None:
    """Dit dans la console pourquoi aucun drapeau n'a pu être affiché (une seule fois par édition)."""
    if not files:
        print(f"[drapeau] {version.code} : aucun fichier trouvé dans {resource_path(FLAGS_DIR)} "
              f"(noms essayés : {', '.join(_candidate_names(version))} ; formats : "
              f"{', '.join(suffix.lstrip('.') for suffix in FLAG_FORMATS)})", file=sys.stderr)
        return
    for path, problem in zip(files, problems):
        print(f"[drapeau] {version.code} : {path.name} illisible — {problem}", file=sys.stderr)


def flag_image(code: str | None, height: int = 16) -> ImageTk.PhotoImage | None:
    """Drapeau de l'édition `code` (« fr_FR »…), ou None s'il est introuvable ou illisible. / Flag image or None."""
    version = get_version(code)
    if version is None:
        return None
    key = (version.code, height)
    if key not in _cache:
        image, files, problems = None, _candidate_files(version), []
        for path in files:                      # on essaie chaque fichier jusqu'à en trouver un qui s'affiche
            image, problem = _render(path, height)
            if image is not None:
                break
            problems.append(problem)
        if image is None:
            _report_failure(version, files, problems)
        _cache[key] = ImageTk.PhotoImage(image) if image is not None else None
    return _cache[key]


def recognized_text(lang: LanguageManager, code: str) -> str:
    """« Exécutable du jeu reconnu en version française » (dans la langue de l'interface)."""
    return lang.t("settings.game_path.exe_recognized", version=lang.t(f"settings.game_path.exe_versions.{code}"))