"""Outil : convertit les anciens fichiers de langue (lang/fr_FR.json) en dossiers (lang/fr_FR/...).
Tool: converts old single-file languages (lang/fr_FR.json) into folders of small JSON files.

Usage (depuis la racine du projet) :
    python tools/convert_lang_to_folders.py                 # convertit toutes les langues pas encore converties
    python tools/convert_lang_to_folders.py fr_FR de_DE     # seulement celles-ci
    python tools/convert_lang_to_folders.py en_GB --force   # reconvertit même si le dossier existe (il est remplacé)

Le rangement est défini UNE seule fois, dans app/language_manager.py (LANG_FILES et ROOT_KEYS) : l'outil et
l'application utilisent exactement les mêmes règles. Chaque conversion est VÉRIFIÉE : le dossier réassemblé doit
redonner exactement l'ancien fichier (aux clés signalées « non rangées » près). Les anciens fichiers ne sont pas touchés.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.language_manager import LANG_FILES, ROOT_KEYS, LanguageTexts  # noqa: E402

MISSING = object()


def get_path(tree: dict, key_path: str) -> Any:
    """La valeur à un chemin de clés « a.b » (MISSING si absente). / The value at a dotted key path."""
    node: Any = tree
    for part in key_path.split("."):
        if not isinstance(node, dict) or part not in node:
            return MISSING
        node = node[part]
    return node


def remove_path(tree: dict, key_path: str) -> None:
    *parents, last = key_path.split(".")
    node = tree
    for part in parents:
        node = node[part]
    del node[last]


def unmapped_paths(old: dict) -> list[str]:
    """Les clés de l'ancien fichier qu'AUCUN fichier du tableau ne reçoit (elles seraient perdues). / Keys no file receives."""
    mapped = {key_path for key_path in LANG_FILES.values() if key_path is not None}
    result = []
    for key, value in old.items():
        if key in ROOT_KEYS or key in mapped:
            continue
        children = [path for path in mapped if path.startswith(key + ".")]
        if children and isinstance(value, dict):
            result += [f"{key}.{child}" for child in value if f"{key}.{child}" not in mapped]
        else:
            result.append(key)
    return result


def split_old_file(old: dict) -> tuple[dict[str, dict], list[str]]:
    """Répartit un ancien fichier unique en {chemin du fichier: contenu}. Renvoie aussi les clés non rangées."""
    files: dict[str, dict] = {}
    for stem, key_path in LANG_FILES.items():
        if key_path is not None:
            value = get_path(old, key_path)
            if value is not MISSING:
                files[stem] = value               # le fichier contient la VALEUR de la clé (sans la clé elle-même)
    for root_key, stem in ROOT_KEYS.items():
        if root_key in old:
            files.setdefault(stem, {})[root_key] = old[root_key]   # fichier « à la racine » : on garde les clés
    return files, unmapped_paths(old)


def convert(old_path: Path, lang_dir: Path, force: bool) -> bool:
    code = old_path.stem
    target = lang_dir / code
    if target.exists() and not force:
        print(f"= {code} : le dossier existe déjà (utiliser --force pour le remplacer)")
        return True
    old = json.loads(old_path.read_text(encoding="utf-8"))
    files, leftover = split_old_file(old)
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.rglob("*.json"):            # --force : on repart d'un dossier propre
        stale.unlink()
    for stem, content in files.items():
        destination = target / f"{stem}.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Vérification : le dossier réassemblé doit redonner l'ancien fichier.
    expected = copy.deepcopy(old)
    for key_path in leftover:
        remove_path(expected, key_path)
    if LanguageTexts(target).to_dict() != expected:
        print(f"✘ {code} : ÉCHEC de la vérification (le dossier réassemblé diffère de l'ancien fichier)")
        return False
    note = f" ; clés NON rangées (ignorées) : {', '.join(leftover)}" if leftover else ""
    print(f"✔ {code} : {len(files)} fichiers écrits et vérifiés{note}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("codes", nargs="*", help="codes de langue à convertir (par défaut : toutes)")
    parser.add_argument("--force", action="store_true", help="remplacer un dossier déjà converti")
    parser.add_argument("--lang-dir", default=str(Path(__file__).resolve().parent.parent / "lang"), help="dossier lang/")
    args = parser.parse_args()
    lang_dir = Path(args.lang_dir)
    old_files = sorted(path for path in lang_dir.glob("*.json") if not args.codes or path.stem in args.codes)
    if not old_files:
        print("Aucun ancien fichier de langue (lang/xx_YY.json) à convertir.")
        return 0
    return 0 if all([convert(path, lang_dir, args.force) for path in old_files]) else 1


if __name__ == "__main__":
    sys.exit(main())