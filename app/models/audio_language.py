"""Langue PARLÉE dans un fichier audio du jeu (par comparaison d'empreintes MD5). / Spoken language of a game audio file.

Certaines éditions du jeu gardent des voix dans une autre langue que celle de l'exécutable (voix restées en anglais dans
une édition tchèque, par exemple). Dans assets/game/sfx/*.json, un son peut donc porter l'empreinte MD5 de son .wav
dans chaque langue :   {"_path": "...", "lang_hash_md5": {"fr_FR": "…", "en_US": "…"}}
On calcule l'empreinte du .wav réellement présent et on cherche à quelle langue elle correspond.

Le texte d'une réplique s'affiche dans la langue DE LA VOIX (celle du .wav), jamais dans celle de l'interface du
gestionnaire : un jeu en russe affiche les répliques en russe, même si le gestionnaire est en français.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.models.file_hash import file_md5
from app.models.resource_table import Resource


@dataclass(frozen=True)
class SpokenLanguage:
    """La langue dans laquelle lire le texte d'un son parlé. / The language a spoken sound's text must be read in."""

    code: str         # langue du texte à afficher (ex. "ru_RU")
    identified: bool  # True si le .wav a été RECONNU par son empreinte MD5 (False : langue du jeu simplement supposée)
    foreign: bool     # True si la voix n'est PAS dans la langue du jeu (voix restée dans une autre langue)


def spoken_language(resource: Resource, wav_path: Path | None, game_language: str | None) -> SpokenLanguage | None:
    """Langue de la voix d'un son parlé (un son qui porte des empreintes MD5), ou None si ce n'en est pas un.
    Language of a spoken sound's voice (a sound carrying MD5 fingerprints), or None for other sounds.

    - l'empreinte du .wav correspond à la langue du jeu → cette langue (reconnue, pas étrangère) ;
    - elle correspond à une autre langue → cette langue (reconnue, étrangère) ;
    - elle ne correspond à rien (son modifié, fichier introuvable…) → on suppose la langue du jeu (non reconnue) ;
    - si le jeu n'est pas reconnu et que rien ne correspond : None (on garde le texte de l'interface).
    """
    if not resource.lang_md5:
        return None
    digest = file_md5(wav_path) if wav_path is not None else None
    matches = resource.languages_for_md5(digest) if digest else []
    if game_language is not None and game_language in matches:   # plusieurs langues peuvent partager le même .wav
        return SpokenLanguage(game_language, True, False)
    if matches:
        return SpokenLanguage(matches[0], True, True)
    return SpokenLanguage(game_language, False, False) if game_language is not None else None