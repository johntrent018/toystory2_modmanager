"""Outil : empreintes MD5 des sons (.wav) d'un dossier de jeu, pour remplir « lang_hash_md5 » dans assets/game/sfx/*.json.
Tool: MD5 fingerprints of a game folder's sounds, to fill "lang_hash_md5" in assets/game/sfx/*.json.

Usage (depuis la racine du projet) :
    python tools/sfx_md5.py "C:\\chemin\\du\\jeu" fr_FR              # tous les sons du jeu
    python tools/sfx_md5.py "C:\\chemin\\du\\jeu" fr_FR buzz         # seulement ceux dont le chemin de clé contient « buzz »

Pour chaque son trouvé dans ce dossier, affiche la ligne à coller dans son objet "lang_hash_md5" :
    sfx.characters.buzz.BUZZINF  data/sfx/BUZZINF.wav
        "fr_FR": "0123456789abcdef0123456789abcdef"
Lance-le sur une installation dont tu connais la langue des voix, pour chaque langue.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.file_hash import file_md5  # noqa: E402
from app.models.resource_table import get_resources, set_game_language  # noqa: E402

def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    game, language = Path(sys.argv[1]), sys.argv[2]
    set_game_language(language)  # certains fichiers portent un autre nom selon l'édition (lang_path) : on cherche les bons
    wanted = sys.argv[3].lower() if len(sys.argv) > 3 else ""
    found = missing = 0
    for resource in get_resources().in_group("sfx"):
        name = ".".join(resource.category) + "." + resource.key
        if wanted not in name.lower():
            continue
        digest = file_md5(game / resource.game_path)
        if digest is None:
            missing += 1
            continue
        found += 1
        print(f"{name}  {resource.game_path.as_posix()}\n    \"{language}\": \"{digest}\"")
    print(f"\n{found} son(s) trouvé(s), {missing} introuvable(s) dans {game}")
    return 0


if __name__ == "__main__":
    sys.exit(main())