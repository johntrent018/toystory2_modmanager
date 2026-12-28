"""Diagnostic : pourquoi l'édition de toy2.exe est-elle (ou n'est-elle pas) reconnue ? / Why is the edition (not) recognised?

Usage (depuis la racine du projet) :
    python tools/diag_exe.py "C:\\chemin\\vers\\toy2.exe"
    python tools/diag_exe.py "C:\\chemin\\vers\\le dossier du jeu"      (cherche toy2.exe dedans)

Pour CHAQUE édition du tableau EXE_VERSIONS, affiche ce que l'appli a lu dans l'exécutable (horodatage à chaque position
testée, mots attendus, mots qui doivent être absents) et si chaque condition est remplie. Quand un mot attendu n'est pas
à sa place, l'outil cherche s'il existe un peu plus loin ou plus tôt (position décalée, autre casse).
Le résultat final est celui de l'appli.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.game_executable import EXE_NAME, EXE_VERSIONS, TIMESTAMP_SIZE, detect_exe_language  # noqa: E402


def nearby(data: bytes, offset: int, word: bytes) -> str:
    """Positions proches (±0x400) où le mot apparaît, sans tenir compte de la casse. / Nearby occurrences."""
    low, found, position = data.lower(), [], max(offset - 0x400, 0)
    while len(found) < 4:
        position = low.find(word.lower(), position, offset + 0x400)
        if position < 0:
            break
        found.append(f"0x{position:X}")
        position += 1
    return ", ".join(found)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    path = Path(sys.argv[1])
    if path.is_dir():
        path = path / EXE_NAME
    if not path.is_file():
        print(f"✘ Fichier introuvable : {path}")
        return 1
    data = path.read_bytes()
    print(f"Fichier : {path}  ({len(data)} octets)\n")
    for version in EXE_VERSIONS:
        stamps = []
        for offset in version.timestamp_offsets:
            found = data[offset:offset + TIMESTAMP_SIZE].hex().upper()
            stamps.append(f"0x{offset:X} → {found or '(hors du fichier)'} {'✔' if found == version.timestamp else '✘'}")
        ok = any(s.endswith("✔") for s in stamps)
        lines = []
        for mark in version.marks:
            found = data[mark.offset:mark.offset + len(mark.text)]
            good = found == mark.text
            ok &= good
            hint = "" if good else f"   → ce mot existe aux positions proches : {nearby(data, mark.offset, mark.text) or 'aucune'}"
            lines.append(f"      {'✔' if good else '✘'} doit contenir {mark.text.decode()!r} à 0x{mark.offset:X} (trouvé : {found!r}){hint}")
        for mark in version.absent:
            found = data[mark.offset:mark.offset + len(mark.text)]
            good = found != mark.text
            ok &= good
            lines.append(f"      {'✔' if good else '✘'} ne doit PAS contenir {mark.text.decode()!r} à 0x{mark.offset:X} (trouvé : {found!r})")
        print(f"{version.code}  [{'CORRESPOND' if ok else '—'}]  horodatage attendu {version.timestamp} : " + " ; ".join(stamps))
        for line in lines:
            print(line)
    print(f"\nRésultat de la détection par l'appli : {detect_exe_language(path) or 'NON RECONNUE'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())