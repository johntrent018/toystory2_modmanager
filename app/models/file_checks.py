"""Contrôles rapides sur les fichiers fournis par l'utilisateur. / Quick checks on user-provided files."""
from __future__ import annotations

from pathlib import Path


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