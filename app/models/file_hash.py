"""Empreinte MD5 d'un fichier (avec mémoire). / MD5 fingerprint of a file (cached)."""
from __future__ import annotations

import hashlib
from pathlib import Path

CHUNK = 1024 * 1024  # on lit par blocs de 1 Mo : un gros fichier ne remplit jamais la mémoire

# Empreintes déjà calculées. La clé contient la taille et la date de modification : si le fichier change
# (mod activé, jeu réinstallé…), l'ancienne empreinte n'est plus utilisée.
_cache: dict[tuple[str, int, int], str] = {}


def file_md5(path: Path) -> str | None:
    """MD5 du fichier en minuscules hexadécimales, ou None s'il est illisible. / MD5 of the file, or None."""
    try:
        info = path.stat()
        key = (str(path), info.st_size, info.st_mtime_ns)
        if key not in _cache:
            digest = hashlib.md5()  # empreinte d'identification, pas de sécurité
            with open(path, "rb") as file:
                for block in iter(lambda: file.read(CHUNK), b""):
                    digest.update(block)
            _cache[key] = digest.hexdigest()
        return _cache[key]
    except OSError:
        return None