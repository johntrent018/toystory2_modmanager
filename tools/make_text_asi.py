"""Outil : génère UN script .asi de texte modifié en ligne de commande, pour vérifier TinyCC et le modèle C. / Build one text .asi.

Usage (depuis la racine du projet) :
    python tools/make_text_asi.py <édition> <groupe/…:clé> "<nouveau texte>" <sortie.asi> [dossier du jeu]

    python tools/make_text_asi.py fr_FR dialogues/1:boss "haha ! je suis plus fort que toi !" essai.asi
    python tools/make_text_asi.py en_US levels_name_selection_screen:1 "my house" essai.asi "C:\\Jeux\\ToyStory2"

Si le dossier du jeu est donné, l'outil compare aussi les octets du texte à ceux de toy2.exe, vérifie le chargeur
(scripts/ModManagerLoader.asi) et dépose le script dans scripts/modmanager/_disabled/ (à vous de le déplacer pour l'activer).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models import asi_scripts  # noqa: E402
from app.models.asi_builder import build_text_script, prepare_patch  # noqa: E402
from app.models.errors import ModError  # noqa: E402
from app.models.game_texts import GameTexts  # noqa: E402
from app.models.resource_table import ResourceId  # noqa: E402
from app.models.text_codec import TextCodec, TextEncodingError  # noqa: E402


def main() -> int:
    if len(sys.argv) < 5:
        print(__doc__)
        return 1
    edition, identifier, new_text, output = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
    game = Path(sys.argv[5]) if len(sys.argv) > 5 else None
    texts = GameTexts.load(edition)
    if texts is None:
        print(f"✘ Pas de fichier de textes pour l'édition {edition} (assets/game/texts/{edition}.json).")
        return 1
    group, _, key = identifier.rpartition(":")
    text = texts.by_id(ResourceId("texts/" + group, key))
    if text is None:
        print(f"✘ Texte introuvable : {identifier}")
        return 1
    if game is not None:
        texts.verify_against_exe(game / "toy2.exe")
    if not texts.is_editable(text):
        print(f"✘ Texte non modifiable (données incohérentes) : {', '.join(texts.problems_of(text))}")
        return 1
    try:
        patch = prepare_patch(text, new_text, TextCodec.for_edition(edition))
        build_text_script([patch], edition, output)
    except TextEncodingError as err:
        print(f"✘ Caractère(s) impossible(s) à écrire dans le jeu : {err.characters!r}")
        return 1
    except ModError as err:
        print(f"✘ {err.key} {err.params}")
        return 1
    print(f"✔ {output} généré ({'repointage' if patch.repoint else 'sur place'}, {len(patch.data)} octets, offset 0x{patch.offset:08X})")
    if game is not None:
        try:
            print("  chargeur :", asi_scripts.ensure_loader(game))
            asi_scripts.install_disabled(game, output.name, output.read_bytes())
            print(f"  installé dans {game / 'scripts' / 'modmanager' / '_disabled' / output.name}")
        except ModError as err:
            print(f"✘ {err.key} {err.params}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())