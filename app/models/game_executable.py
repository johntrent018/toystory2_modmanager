"""Reconnaissance de l'édition (langue) de l'exécutable du jeu, toy2.exe. / Recognising the game's edition (language).

Les textes du jeu sont des octets de toy2.exe, et leur position dépend de l'édition. On identifie donc l'édition grâce
au TABLEAU `EXE_VERSIONS` ci-dessous : chaque ligne décrit UNE édition avec tout ce qu'il faut pour la reconnaître.
Corriger une valeur ou ajouter une édition = modifier ou ajouter une ligne, rien d'autre.

Pour reconnaître une édition, il faut que TOUTES ses conditions soient vraies :
  1. son HORODATAGE de compilation (4 octets) se trouve à l'un de ses `timestamp_offsets` ;
  2. chacun de ses `marks` (mots attendus à une position précise) est bien présent ;
  3. aucun de ses `absent` (mots qui ne doivent PAS être là) n'est présent.

Cas particulier : les éditions américaine, tchèque, polonaise et russe ont le MÊME horodatage (les trois dernières sont
l'exécutable américain retouché octet par octet, sans recompilation). Elles se distinguent par les mots « OUI / NON » du
menu de sauvegarde, à des positions précises :
    US        : YES / NO uniquement
    tchèque   : YES / NO (laissés par les développeurs) ET ANO / NE
    polonaise : YES / NO (laissés par les développeurs) ET TAK / NIE
    russe     : ni YES ni NO, mais EA / NFS à leur place
Une édition n'est donc reconnue que si ses PROPRES mots sont là ; l'américaine, en plus, exige l'absence des mots
tchèques et polonais (elle n'a QUE YES/NO). Du coup l'ORDRE des lignes n'a pas d'importance.

Si aucune ligne ne correspond (exécutable inconnu, modifié, tronqué…), la langue est « non reconnue » (None) : l'appli
reste utilisable, mais les modifications de texte ne sont pas proposées.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

EXE_NAME = "toy2.exe"
TIMESTAMP_SIZE = 4

# Où se trouve l'horodatage selon la famille d'exécutable (les exécutables dérivés de l'américain ont un en-tête plus loin).
OFFSET_STANDARD = 0xF8     # de 0xF8 à 0xFB : éditions compilées séparément
OFFSET_US_BASED = 0x108    # de 0x108 à 0x10B : édition américaine et éditions dérivées de l'exécutable américain


@dataclass(frozen=True)
class StringMark:
    """Des octets (un mot) attendus à une position précise du fichier. / Expected bytes at a given offset."""

    offset: int
    text: bytes


@dataclass(frozen=True)
class ExeVersion:
    """Une édition officielle du jeu. / An official game edition."""

    code: str                  # code de l'édition : nom du fichier assets/game/texts/<code>.json (ex. "fr_FR")
    region: str                # nom de la région (pour mémoire)
    timestamp: str             # les 4 octets de l'horodatage, en hexadécimal, DANS L'ORDRE DU FICHIER (ex. "FA568C38")
    flag: str                  # digramme du pays dont on affiche le drapeau (assets/icons/flags/<digramme>.svg)
    timestamp_offsets: tuple[int, ...] = (OFFSET_STANDARD,)   # position(s) possible(s) de l'horodatage
    marks: tuple[StringMark, ...] = ()                        # mots à retrouver en plus (éditions à horodatage partagé)
    absent: tuple[StringMark, ...] = ()                       # mots qui ne doivent PAS être présents

    def matches(self, exe: BinaryIO) -> bool:
        """Cet exécutable ouvert correspond-il à cette édition ? / Does this open executable match this edition?"""
        if not any(_read_at(exe, offset, TIMESTAMP_SIZE).hex().upper() == self.timestamp for offset in self.timestamp_offsets):
            return False
        if not all(_read_at(exe, mark.offset, len(mark.text)) == mark.text for mark in self.marks):
            return False
        return not any(_read_at(exe, mark.offset, len(mark.text)) == mark.text for mark in self.absent)


# Les mots (positions en hexadécimal dans toy2.exe). Les noms disent à quelle édition ils appartiennent.
US_YES, US_NO = StringMark(0x0F5CB0, b"YES"), StringMark(0x0F5CBC, b"NO")
CZ_ANO, CZ_NE = StringMark(0x127079, b"ano"), StringMark(0x127085, b"ne")
PL_TAK, PL_NIE = StringMark(0x12714C, b"tak"), StringMark(0x127158, b"nie")
RU_EA, RU_NFS = StringMark(0x0F5CB0, b"ea"), StringMark(0x0F5CBC, b"nfs")

EXE_VERSIONS = (
    # emplacement à confirmer : les deux sont acceptés
    ExeVersion("cz_CZ", "Czech", "B4791938", "CZ", (OFFSET_US_BASED, OFFSET_STANDARD), (US_YES, US_NO, CZ_ANO, CZ_NE)),
    ExeVersion("po_PO", "Polish", "B4791938", "PL", (OFFSET_US_BASED,), (US_YES, US_NO, PL_TAK, PL_NIE)),
    ExeVersion("ru_RU", "Russian", "B4791938", "RU", (OFFSET_US_BASED,), (RU_EA, RU_NFS)),
    ExeVersion("en_US", "US", "B4791938", "US", (OFFSET_US_BASED,), (US_YES, US_NO), absent=(CZ_ANO, CZ_NE, PL_TAK, PL_NIE)),
    ExeVersion("en_GB", "UK", "FF958338", "GB"),
    ExeVersion("fr_FR", "French", "FA568C38", "FR"),
    ExeVersion("de_DE", "German", "35989838", "DE"),
    ExeVersion("se_SV", "Swedish", "EB3AA038", "SE"),
    ExeVersion("no_NO", "Norwegian", "B447A138", "NO"),
    ExeVersion("es_ES", "Spanish", "F94FA138", "ES"),
    ExeVersion("nl_NL", "Dutch", "513CA438", "NL"),
    ExeVersion("da_DK", "Danish", "6BC1AA38", "DK"),
    ExeVersion("it_IT", "Italian", "B0EFAA38", "IT"),
    ExeVersion("fi_FI", "Finnish", "A617AB38", "FI"),
)


def get_version(code: str | None) -> ExeVersion | None:
    """L'édition portant ce code, ou None. / The edition with this code, or None."""
    return next((version for version in EXE_VERSIONS if version.code == code), None)


def _read_at(file: BinaryIO, offset: int, size: int) -> bytes:
    """`size` octets à partir de `offset` (moins si le fichier est trop court). / Bytes at an offset."""
    file.seek(offset)
    return file.read(size)


def detect_exe_language(exe_path: Path) -> str | None:
    """Code de l'édition (« fr_FR », « en_US »…) de l'exécutable, ou None s'il n'est pas reconnu.
    Edition code of the executable, or None if not recognised.

    Ne plante jamais : fichier absent, illisible ou tronqué → None.
    """
    try:
        with open(exe_path, "rb") as exe:
            for version in EXE_VERSIONS:
                if version.matches(exe):
                    return version.code
    except OSError:
        return None
    return None