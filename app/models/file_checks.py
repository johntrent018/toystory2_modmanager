"""Contrôles rapides sur les fichiers fournis par l'utilisateur. / Quick checks on user-provided files."""
from __future__ import annotations

from pathlib import Path
from app.models.ngn import NgnError, bmp_format

def has_expected_signature(path: Path, extension: str) -> bool:
    """Le début du fichier correspond-il au format annoncé par `extension` ?
    Does the start of the file match the format announced by `extension`?

    On ne lit que 16 octets : c'est un garde-fou contre un fichier mal nommé (un .mp3 renommé en .wav,
    un document renommé en .mpg…), pas une validation complète du format.
    """
    try:
        with open(path, "rb") as file:
            head = file.read(16)
    except OSError:
        return False
    if extension == ".wav":
        return head[:4] == b"RIFF" and head[8:12] == b"WAVE"
    if extension == ".bmp":
        return head[:2] == b"BM"
    if extension == ".mpg":
        return head[:3] == b"\x00\x00\x01"  # code de début MPEG (flux programme ou séquence vidéo)
    return True  # .ngn et autres : pas de contrôle de signature

def bmp_problem(header: bytes, width: int, height: int, bits: int) -> str | None:
    """Décrit ce qui ne va pas dans l'en-tête d'un BMP (54 premiers octets), ou None s'il est conforme.

    Format exigé : exactement `width`x`height` pixels, `bits` bits par pixel, non compressé, orienté
    « de bas en haut » (hauteur positive) et avec l'en-tête classique de 40 octets, comme les textures
    d'origine du jeu.
    """
    try:
        found_width, found_height, found_bits, compression = bmp_format(header)
    except NgnError:
        return "pas un BMP"
    if int.from_bytes(header[14:18], "little") != 40:  # en-tête « BITMAPINFOHEADER » classique, comme le jeu
        return "en-tête BMP non standard (enregistrer sans informations d'espace colorimétrique)"
    if (found_width, found_height, found_bits, compression) != (width, height, bits, 0):
        compressed = ", compressé" if compression else ""
        return f"{found_width}×{found_height}, {found_bits} bits{compressed}"
    return None