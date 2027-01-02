"""Génération des scripts .asi de textes modifiés (C → TinyCC). / Building the modified-text .asi scripts.

Un script .asi est une DLL que le jeu charge au démarrage (via ModManagerLoader.asi) : il modifie les textes EN MÉMOIRE,
toy2.exe n'est jamais touché. Pour chaque texte modifié :
  - plus court ou de même longueur → les octets sont réécrits sur place (complétés par des espaces) : PatchBytes ;
  - plus long → le nouveau texte est copié ailleurs en mémoire et tous les pointeurs vers l'ancien sont redirigés : RepointText.

Le C est produit à partir de assets/others/text_mod_template.c (où __PATCH_CALLS__ et __DIALOGUE_BUFFER_ADDRESS__ sont
remplacés), puis compilé avec TinyCC (assets/others/tcc/tcc.exe), fourni avec le gestionnaire.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from app.app_paths import resource_path
from app.models.errors import ModError
from app.models.game_texts import GameText
from app.models.text_codec import TextCodec, dialogue_buffer_address

TEMPLATE_FILE = "assets/others/text_mod_template.c"
TCC_EXE = "assets/others/tcc/tcc.exe"
CALLS_PLACEHOLDER = "__PATCH_CALLS__"
BUFFER_PLACEHOLDER = "__DIALOGUE_BUFFER_ADDRESS__"
COMPILE_TIMEOUT = 60   # secondes


@dataclass(frozen=True)
class TextPatch:
    """Une modification de texte prête à être écrite dans le script. / A text change ready to be written in the script."""

    offset: int       # adresse du premier octet dans toy2.exe (offset FICHIER)
    data: bytes       # octets à écrire : complétés par des espaces (sur place) ou terminés par un octet nul (repointage)
    repoint: bool     # True : plus long que l'original → copié ailleurs en mémoire, pointeurs redirigés


def prepare_patch(text: GameText, new_text: str, codec: TextCodec) -> TextPatch:
    """La modification qui remplace `text` par `new_text`. Lève TextEncodingError si un caractère est impossible.
    The patch replacing `text` with `new_text`.
    """
    data = codec.encode(new_text)
    if len(data) > text.length:
        return TextPatch(text.start, data + b"\x00", True)             # plus long : repointage
    return TextPatch(text.start, data.ljust(text.length, b" "), False)  # sinon : sur place, complété par des espaces


def build_c_source(template: str, patches: list[TextPatch], buffer_address: int) -> str:
    """Le code C final : le modèle dont les deux marqueurs sont remplacés. / The final C code."""
    if CALLS_PLACEHOLDER not in template or BUFFER_PLACEHOLDER not in template:
        raise ModError("errors.asi_template_invalid")
    lines: list[str] = []
    for index, patch in enumerate(patches):
        array = ", ".join(f"0x{byte:02X}" for byte in patch.data)
        lines.append(f"    const BYTE data_{index}[] = {{ {array} }};")
        function = "RepointText" if patch.repoint else "PatchBytes"
        lines.append(f"    {function}(0x{patch.offset:08X}, data_{index}, {len(patch.data)});")
    return template.replace(CALLS_PLACEHOLDER, "\n".join(lines)).replace(BUFFER_PLACEHOLDER, f"0x{buffer_address:08X}")


def compile_asi(source: str, output: Path, tcc: Path | None = None) -> None:
    """Compile du code C en .asi avec TinyCC. Le fichier final n'apparaît que si la compilation réussit. / Compile with TinyCC."""
    tcc = tcc or resource_path(TCC_EXE)
    if not tcc.is_file():
        raise ModError("errors.tcc_missing", path=str(tcc))
    with tempfile.TemporaryDirectory() as folder:
        source_file, built = Path(folder) / "text_mod.c", Path(folder) / "text_mod.asi"
        source_file.write_text(source, encoding="utf-8")
        try:
            result = subprocess.run([str(tcc), "-shared", str(source_file), "-o", str(built)], capture_output=True, text=True,
                                    timeout=COMPILE_TIMEOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired) as err:
            raise ModError("errors.asi_compile_failed", detail=str(err)) from err
        if result.returncode != 0 or not built.is_file():
            raise ModError("errors.asi_compile_failed", detail=(result.stderr or result.stdout or "").strip()[:600])
        output.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(built), str(output))
        except OSError as err:
            raise ModError("errors.write_failed", path=str(output), reason=str(err)) from err


def build_text_script(patches: list[TextPatch], edition: str | None, output: Path,
                      template: Path | None = None, tcc: Path | None = None) -> None:
    """Génère le script .asi d'un mod de textes pour l'édition `edition`. / Generate a text mod's .asi script."""
    if not patches:
        raise ModError("errors.asi_no_patch")
    template_path = template or resource_path(TEMPLATE_FILE)
    try:
        template_text = template_path.read_text(encoding="utf-8")
    except OSError as err:
        raise ModError("errors.asi_template_invalid") from err
    compile_asi(build_c_source(template_text, patches, dialogue_buffer_address(edition)), output, tcc)