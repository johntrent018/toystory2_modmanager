"""Conversion entre le texte lisible (ce que tape l'utilisateur) et les octets des textes du jeu. / Text <-> game bytes.

Les textes du jeu sont des octets ANSI. Deux familles d'éditions :
  - alphabet latin (français, anglais, allemand…) : un caractère = un octet (latin-1), les accents sont des octets ANSI
    (é = e9) listés dans « special_characters_binary_value » ;
  - alphabet remappé (russe…) : les textures de police contiennent l'alphabet de la langue AUX POSITIONS des lettres latines.
    Le jeu écrit donc des lettres latines pour dire « affiche le glyphe qui est à cette position » (« да » s'écrit « ea »).
    La table « alphabets_translations » donne, position par position, la lettre latine et le caractère de la langue.

L'utilisateur ne voit JAMAIS les octets : il tape et lit dans sa langue. Le jeu ne sait afficher que des minuscules :
la saisie est mise en minuscules avant l'encodage.

Tout vient du fichier assets/game/texts/_info.json.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.app_paths import resource_path

TEXTS_DIR = "assets/game/texts"
INFO_FILE = "_info.json"


class TextEncodingError(ValueError):
    """Un caractère ne peut pas s'écrire dans le jeu. / A character cannot be written in the game."""

    def __init__(self, characters: str) -> None:
        super().__init__(characters)
        self.characters = characters   # les caractères fautifs, sans doublon, dans l'ordre


class TextCodec:
    """Le codec d'UNE édition. / The codec of ONE edition."""

    def __init__(self, special: dict[str, int], latin: list[str], local: list[str] | None) -> None:
        self._special = special
        self._to_latin: dict[str, str] = {}       # caractère de la langue → lettre latine « positionnelle »
        self._from_latin: dict[str, str] = {}     # lettre latine « positionnelle » → caractère de la langue
        self._remapped = False                    # cette édition a-t-elle un alphabet remappé ?
        self._replaced_latin: set[str] = set()    # lettres latines qui ne sont PLUS elles-mêmes dans cette édition
        if local:
            self._remapped = True
            for latin_char, local_char in zip(latin, local):
                self._to_latin[local_char] = latin_char
                self._from_latin[latin_char] = local_char
                if local_char != latin_char:
                    self._replaced_latin.add(latin_char)

    # ----------------------------------------------------------------- création

    @classmethod
    def for_edition(cls, edition: str | None) -> "TextCodec":
        """Le codec de cette édition (latin simple si l'édition n'a pas de table d'alphabet). / The edition's codec."""
        return _codec_for(edition)

    # ------------------------------------------------------------------ encodage

    def _encode_char(self, char: str) -> int | None:
        """L'octet d'un caractère (déjà en minuscules), ou None s'il n'existe pas dans cette édition."""
        mapped = self._to_latin.get(char)
        if mapped is None:
            if char in self._replaced_latin:
                return None                  # ex. « a » dans un jeu russe : cette position affiche « а », pas la lettre latine
            mapped = char
        if mapped in self._special:
            return self._special[mapped]
        try:
            return mapped.encode("latin-1")[0]
        except UnicodeEncodeError:
            return None

    def unsupported_characters(self, text: str) -> str:
        """Les caractères de `text` impossibles à écrire dans cette édition (sans doublon, dans l'ordre). / Unwritable characters."""
        bad: list[str] = []
        for char in text.lower():
            if self._encode_char(char) is None and char not in bad:
                bad.append(char)
        return "".join(bad)

    def encode(self, text: str) -> bytes:
        """Le texte en octets du jeu (en minuscules). Lève TextEncodingError s'il contient un caractère impossible. / Encode."""
        bad = self.unsupported_characters(text)
        if bad:
            raise TextEncodingError(bad)
        return bytes(self._encode_char(char) for char in text.lower())

    def decode(self, data: bytes) -> str:
        """Les octets du jeu en texte lisible dans la langue de l'édition. / Game bytes to readable text."""
        return "".join(self._from_latin.get(char, char) for char in data.decode("latin-1"))


def caret_problem(text: str) -> bool:
    """Le nombre de « ^ » est-il impair ? Un mot encadré par deux « ^ » est mis en valeur par le jeu ; un « ^ » seul
    laisserait tout le reste du texte en couleur. / Is the number of carets odd?
    """
    return text.count("^") % 2 == 1

DEFAULT_DIALOGUE_BUFFER = 0x0010A298   # adresse de l'édition américaine, utilisée si l'édition n'a pas la sienne


def dialogue_buffer_address(edition: str | None) -> int:
    """Adresse (relative à la base de toy2.exe) du buffer de dialogues de cette édition. / Dialogue buffer address of an edition.

    Elle vient de l'objet « dialogues_buffer_addresses » de _info.json ({"en_US": "0010A298", …}) ; à défaut (édition pas encore
    renseignée ou non reconnue), c'est celle de l'édition américaine.
    """
    addresses = _load_info().get("dialogues_buffer_addresses", {})
    for code in (edition, "en_US"):
        value = addresses.get(code) if isinstance(addresses, dict) and code else None
        try:
            return int(str(value), 16) if value else DEFAULT_DIALOGUE_BUFFER
        except ValueError:
            continue
    return DEFAULT_DIALOGUE_BUFFER

@lru_cache(maxsize=8)
def _codec_for(edition: str | None) -> TextCodec:
    info = _load_info()
    translations = info.get("alphabets_translations", {})
    special = {char: int(value, 16) for char, value in info.get("special_characters_binary_value", {}).items()}
    latin = translations.get("latin", [])
    local = translations.get(edition) if edition and edition != "latin" else None
    return TextCodec(special, latin, local if isinstance(local, list) else None)


def _load_info() -> dict:
    try:
        with open(resource_path(TEXTS_DIR) / INFO_FILE, encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}