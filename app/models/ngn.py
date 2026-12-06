"""Lecture et modification de fichiers NGN (conteneur de ressources de Toy Story 2 PC).
Reading and editing NGN files (Toy Story 2 PC resource container).

Structure d'un NGN (vérifiée sur de vrais fichiers de niveau et de gfx) :

    fichier = suite de "chunks" (blocs) : [étiquette u32][taille u32][contenu de `taille` octets]
              (nombres en little-endian) ; le dernier chunk est souvent vide (étiquette 0, taille 0),
              mais pas toujours (les NGN du dossier gfx n'en ont pas).

    chunk 0x0104 = TEXTURES : [nombre u32] puis, pour chaque texture :
              [taille_bmp u32][longueur_du_nom u32][nom ASCII][fichier BMP complet de `taille_bmp` octets]

Les autres chunks (géométrie, personnages, portails…) ne sont PAS interprétés : ils sont conservés
tels quels, octet pour octet, ce qui garantit qu'une relecture + réécriture sans modification redonne
exactement le même fichier.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

TAG_TEXTURES = 0x0104
_HEADER = struct.Struct("<II")   # étiquette, taille
_U32 = struct.Struct("<I")


class NgnError(Exception):
    """Fichier NGN illisible ou incohérent. / Unreadable or inconsistent NGN file."""


@dataclass
class NgnTexture:
    """Une texture du NGN : un nom (ex. "tex16") et un fichier BMP complet. / A texture: name + full BMP."""

    name: str
    bmp: bytes

    @property
    def size(self) -> tuple[int, int]:
        """(largeur, hauteur) en pixels, lus dans l'en-tête BMP. / (width, height) from the BMP header."""
        width, height = struct.unpack_from("<ii", self.bmp, 18)
        return width, abs(height)


@dataclass
class NgnFile:
    """Un NGN décomposé en chunks. / An NGN split into chunks."""

    chunks: list[tuple[int, bytes]] = field(default_factory=list)  # (étiquette, contenu), dans l'ordre

    # ------------------------------------------------------------------ lecture / écriture

    @classmethod
    def from_bytes(cls, data: bytes) -> "NgnFile":
        """Découpe le fichier en chunks. Raises NgnError si la structure est incohérente."""
        chunks, pos = [], 0
        while pos < len(data):
            if pos + _HEADER.size > len(data):
                raise NgnError("En-tête de chunk tronqué")
            tag, size = _HEADER.unpack_from(data, pos)
            pos += _HEADER.size
            if pos + size > len(data):
                raise NgnError(f"Chunk 0x{tag:04x} plus grand que le fichier")
            chunks.append((tag, data[pos:pos + size]))
            pos += size
        return cls(chunks)

    def to_bytes(self) -> bytes:
        """Reconstruit le fichier. / Rebuild the file."""
        return b"".join(_HEADER.pack(tag, len(payload)) + payload for tag, payload in self.chunks)

    # ------------------------------------------------------------------ textures

    def _texture_chunk_index(self) -> int:
        for index, (tag, _payload) in enumerate(self.chunks):
            if tag == TAG_TEXTURES:
                return index
        raise NgnError("Pas de chunk de textures dans ce NGN")

    def textures(self) -> list[NgnTexture]:
        """Les textures du NGN, dans l'ordre. / The textures, in order."""
        payload = self.chunks[self._texture_chunk_index()][1]
        try:
            (count,) = _U32.unpack_from(payload, 0)
            pos, result = 4, []
            for _ in range(count):
                bmp_size, name_len = struct.unpack_from("<II", payload, pos)
                pos += 8
                name = payload[pos:pos + name_len].decode("ascii")
                pos += name_len
                bmp = payload[pos:pos + bmp_size]
                if len(bmp) != bmp_size or bmp[:2] != b"BM" or _U32.unpack_from(bmp, 2)[0] != bmp_size:
                    raise NgnError(f"Texture {name} : BMP incohérent")
                pos += bmp_size
                result.append(NgnTexture(name, bmp))
        except (struct.error, UnicodeDecodeError) as err:
            raise NgnError("Chunk de textures illisible") from err
        if pos != len(payload):
            raise NgnError("Octets en trop à la fin du chunk de textures")
        return result

    def set_textures(self, textures: list[NgnTexture]) -> None:
        """Remplace la liste des textures et recalcule le chunk (la taille se met à jour toute seule)."""
        parts = [_U32.pack(len(textures))]
        for texture in textures:
            name = texture.name.encode("ascii")
            parts.append(struct.pack("<II", len(texture.bmp), len(name)) + name + texture.bmp)
        index = self._texture_chunk_index()
        self.chunks[index] = (TAG_TEXTURES, b"".join(parts))

    def replace_texture(self, name: str, bmp: bytes) -> None:
        """Remplace le BMP de la texture `name` (le BMP peut avoir une taille différente)."""
        if bmp[:2] != b"BM" or len(bmp) < 54 or _U32.unpack_from(bmp, 2)[0] != len(bmp):
            raise NgnError("Fichier BMP invalide")
        textures = self.textures()
        for texture in textures:
            if texture.name == name:
                texture.bmp = bmp
                self.set_textures(textures)
                return
        raise NgnError(f"Texture {name} introuvable")


def bmp_format(data: bytes) -> tuple[int, int, int, int]:
    """(largeur, hauteur signée, bits par pixel, compression) lus dans l'en-tête d'un BMP.
    Raises NgnError si ce n'est pas un BMP lisible.
    """
    if len(data) < 54 or data[:2] != b"BM":
        raise NgnError("Fichier BMP invalide")
    width, height, _planes, bits, compression = struct.unpack_from("<iiHHI", data, 18)
    return width, height, bits, compression


def apply_texture_patches(ngn_bytes: bytes, patches: list[tuple[str, bytes]]) -> bytes:
    """Remplace des textures dans un NGN ; renvoie le nouveau fichier. patches = [(nom de texture, BMP), …]."""
    ngn = NgnFile.from_bytes(ngn_bytes)
    for texture, bmp in patches:
        ngn.replace_texture(texture, bmp)
    return ngn.to_bytes()