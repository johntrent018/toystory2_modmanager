"""Langue PARLÉE dans un fichier audio du jeu (par comparaison d'empreintes MD5). / Spoken language of a game audio file.

Certaines éditions du jeu gardent des voix dans une autre langue que celle de l'exécutable (voix restées en anglais dans
une édition tchèque, par exemple). Dans assets/game/sfx/*.json, un son peut donc porter l'empreinte MD5 de son .wav
dans chaque langue :   {"_path": "...", "lang_hash_md5": {"fr_FR": "…", "en_US": "…"}}
On calcule l'empreinte du .wav réellement présent et on cherche à quelle langue elle correspond.
"""
from __future__ import annotations

from pathlib import Path

from app.models.file_hash import file_md5
from app.models.resource_table import Resource


def spoken_language(resource: Resource, wav_path: Path | None, game_language: str | None) -> str | None:
    """Langue du .wav, SI elle est reconnue ET différente de celle de l'exécutable du jeu ; sinon None.
    Spoken language of the .wav, only if recognised AND different from the game executable's language.

    None veut dire « rien de particulier à signaler » : le son n'a pas d'empreintes, il est introuvable, ses octets ne
    correspondent à aucune langue connue (son modifié…), ou il est dans la langue du jeu (cas normal).
    Si l'exécutable n'est pas reconnu (game_language None), toute langue reconnue est signalée.
    """
    if not resource.lang_md5 or wav_path is None:
        return None
    digest = file_md5(wav_path)
    if digest is None:
        return None
    matches = resource.languages_for_md5(digest)
    if not matches or game_language in matches:  # même empreinte pour plusieurs langues dont celle du jeu : normal
        return None
    return matches[0]