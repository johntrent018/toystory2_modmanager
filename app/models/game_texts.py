"""Les textes du jeu (noms de niveaux, dialogues) d'une édition, avec la validation de leurs données. / Game texts of an edition.

assets/game/texts/<édition>.json décrit chaque texte : où il se trouve dans toy2.exe et quels octets il contient.

    "dialogues": {"4": {"boss": {"offset_start": "000F169C", "offset_end": "000F170B",
                                 "ansi_content": "ha ha ha…", "binary_content": "68 61 20 …"}}}

Chaque texte est une RESSOURCE comme une musique ou un écran : catégorie « texts/dialogues/4 », clé « boss ».

Un texte dont les données sont incohérentes n'est PAS modifiable (on préfère un texte grisé avec un avertissement à un
jeu qui plante) : adresses mal formées, plage qui ne correspond pas au nombre d'octets, texte qui ne correspond pas aux
octets, chevauchement avec un autre texte, et — vérifié séparément — octets différents de ceux de toy2.exe.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.app_paths import resource_path
from app.models.resource_table import ResourceId
from app.models.text_codec import TEXTS_DIR

ADDRESS = re.compile(r"[0-9A-Fa-f]{8}")   # 8 chiffres hexadécimaux, ex. 000F169C

# Les codes de problème (la vue les traduit : texts.problem.<code>)
BAD_ADDRESS = "bad_address"        # adresse absente ou mal formée
BAD_RANGE = "bad_range"            # la fin est avant le début
BAD_BYTES = "bad_bytes"            # binary_content n'est pas de l'hexadécimal valide
RANGE_SIZE = "range_size"          # la plage d'adresses ne contient pas autant d'octets que binary_content
TEXT_MISMATCH = "text_mismatch"    # ansi_content ne correspond pas aux octets
OVERLAP = "overlap"                # chevauche un autre texte
EXE_MISMATCH = "exe_mismatch"      # les octets de toy2.exe à cette adresse sont différents de ceux du JSON


@dataclass(frozen=True)
class GameText:
    """Un texte du jeu. / One game text."""

    group: tuple[str, ...]            # ex. ("dialogues", "4") ou ("levels_name_selection_screen",)
    key: str                          # ex. "boss" ou "6"
    start: int | None                 # adresse du premier octet dans toy2.exe (None si invalide)
    end: int | None                   # adresse du dernier octet (None si invalide)
    original: bytes                   # octets d'origine (binary_content)
    problems: tuple[str, ...] = ()    # codes de problème trouvés dans les DONNÉES (vide = sain)

    @property
    def id(self) -> ResourceId:
        return ResourceId("texts/" + "/".join(self.group), self.key)

    @property
    def length(self) -> int:
        """Nombre d'octets du texte d'origine (= nombre de caractères). / Original length in bytes."""
        return len(self.original)


@dataclass
class GameTexts:
    """Tous les textes d'une édition. / All the texts of an edition."""

    edition: str
    texts: list[GameText]                                            # dans l'ordre du fichier
    _exe_problems: set[ResourceId] = field(default_factory=set)      # textes dont les octets diffèrent de toy2.exe

    def by_id(self, resource_id: ResourceId) -> GameText | None:
        return next((text for text in self.texts if text.id == resource_id), None)

    def problems_of(self, text: GameText) -> tuple[str, ...]:
        """Tous les problèmes d'un texte : ceux des données et, après verify_against_exe, celui de l'exécutable."""
        return text.problems + ((EXE_MISMATCH,) if text.id in self._exe_problems else ())

    def is_editable(self, text: GameText) -> bool:
        return not self.problems_of(text)

    def verify_against_exe(self, exe_path: Path) -> bool:
        """Compare les octets de chaque texte sain à ceux de toy2.exe (une seule fois, à l'ouverture de l'onglet).
        Compare each sound text's bytes with toy2.exe's (once, when the tab opens).

        Renvoie False si l'exécutable est illisible : rien n'est alors vérifié et rien n'est grisé pour ce motif.
        """
        self._exe_problems.clear()
        try:
            with open(exe_path, "rb") as exe:
                for text in self.texts:
                    if text.problems or text.start is None:
                        continue
                    exe.seek(text.start)
                    if exe.read(text.length) != text.original:
                        self._exe_problems.add(text.id)
        except OSError:
            self._exe_problems.clear()
            return False
        return True

    @classmethod
    def load(cls, edition: str | None) -> "GameTexts | None":
        """Les textes de cette édition, ou None si le fichier n'existe pas (édition pas encore traitée). / Load, or None."""
        if not edition:
            return None
        path = resource_path(TEXTS_DIR) / f"{edition}.json"
        if not path.is_file():
            return None
        try:
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        texts: list[GameText] = []
        _collect(data, (), texts)
        _flag_overlaps(texts)
        return cls(edition, texts)


def _collect(node: dict[str, Any], group: tuple[str, ...], out: list[GameText]) -> None:
    """Parcourt le JSON : un objet qui porte « offset_start » est un texte, les autres sont des groupes. Les clés « _x » sont ignorées."""
    for key, value in node.items():
        if key.startswith("_") or not isinstance(value, dict):
            continue
        if "offset_start" in value or "binary_content" in value:
            out.append(_parse(group, key, value))
        else:
            _collect(value, group + (key,), out)


def _parse(group: tuple[str, ...], key: str, entry: dict[str, Any]) -> GameText:
    problems: list[str] = []
    start_text, end_text = entry.get("offset_start"), entry.get("offset_end")
    start = end = None
    if isinstance(start_text, str) and isinstance(end_text, str) and ADDRESS.fullmatch(start_text) and ADDRESS.fullmatch(end_text):
        start, end = int(start_text, 16), int(end_text, 16)
        if end < start:
            problems.append(BAD_RANGE)
    else:
        problems.append(BAD_ADDRESS)
    original = b""
    try:
        original = bytes.fromhex(str(entry.get("binary_content", "")).replace(" ", ""))
    except ValueError:
        problems.append(BAD_BYTES)
    if not original and BAD_BYTES not in problems:
        problems.append(BAD_BYTES)                     # un texte vide n'a rien à modifier
    if start is not None and end is not None and end >= start and original and end - start + 1 != len(original):
        problems.append(RANGE_SIZE)
    if original and BAD_BYTES not in problems and original.decode("latin-1") != entry.get("ansi_content"):
        problems.append(TEXT_MISMATCH)
    return GameText(group, key, start, end, original, tuple(problems))


def _flag_overlaps(texts: list[GameText]) -> None:
    """Ajoute OVERLAP aux textes dont la plage en chevauche une autre (les DEUX sont signalés). / Flag overlapping texts."""
    ranged = sorted((index for index, text in enumerate(texts) if text.start is not None and text.end is not None and text.end >= text.start),
                    key=lambda index: texts[index].start)
    flagged: set[int] = set()
    furthest = None                                     # l'indice dont la fin est la plus lointaine parmi ceux déjà vus
    for index in ranged:
        if furthest is not None and texts[index].start <= texts[furthest].end:
            flagged.update((index, furthest))
        if furthest is None or texts[index].end > texts[furthest].end:
            furthest = index
    for index in flagged:
        text = texts[index]
        texts[index] = GameText(text.group, text.key, text.start, text.end, text.original, text.problems + (OVERLAP,))