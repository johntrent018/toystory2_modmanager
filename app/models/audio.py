"""Aperçu audio des fichiers WAV (lecture, pause, déplacement dans le son). / WAV audio preview.

Aucune dépendance externe et aucun Tkinter ici :
  - la lecture/découpe des WAV utilise le module standard `wave` (WAV PCM : le format des sons du jeu) ;
  - la lecture sonore passe par `winsound` (module standard de Windows).

`winsound` ne sait que « jouer ce fichier » et « arrêter » : il n'a ni pause ni déplacement. On les simule :
pour reprendre ou se déplacer à l'instant T, on écrit un WAV temporaire qui COMMENCE à T et on le joue
(les effets sonores sont courts, donc c'est instantané). Le temps affiché est calculé avec une horloge.
"""
from __future__ import annotations

import atexit
import functools
import io
import shutil
import sys
import tempfile
import time
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol


@dataclass(frozen=True)
class WavInfo:
    """Caractéristiques d'un WAV. / WAV characteristics."""

    duration: float      # secondes
    channels: int
    sample_rate: int
    sample_width: int    # octets par échantillon


def read_wav_info(source: bytes | Path) -> WavInfo | None:
    """Lit l'en-tête d'un WAV PCM ; None si le fichier est illisible ou d'un autre format (flottant, ADPCM…)."""
    try:
        with wave.open(io.BytesIO(source) if isinstance(source, bytes) else str(source), "rb") as wav:
            rate = wav.getframerate()
            if rate <= 0:
                return None
            return WavInfo(wav.getnframes() / rate, wav.getnchannels(), rate, wav.getsampwidth())
    except (wave.Error, EOFError, OSError):
        return None

def slice_wav(source: bytes | Path, start: float) -> bytes:
    """WAV qui commence à `start` secondes (le reste du son, même format). / WAV starting at `start`.

    `source` est un fichier (lu à la demande, ce qui évite de garder de longues musiques en mémoire)
    ou un contenu en mémoire.
    """
    if start <= 0:
        return source if isinstance(source, bytes) else source.read_bytes()
    with wave.open(io.BytesIO(source) if isinstance(source, bytes) else str(source), "rb") as src:
        first = min(int(start * src.getframerate()), src.getnframes())
        src.setpos(first)
        frames = src.readframes(src.getnframes() - first)
        channels, width, rate = src.getnchannels(), src.getsampwidth(), src.getframerate()
    out = io.BytesIO()
    with wave.open(out, "wb") as dst:
        dst.setnchannels(channels)
        dst.setsampwidth(width)
        dst.setframerate(rate)
        dst.writeframes(frames)
    return out.getvalue()

def format_time(seconds: float) -> str:
    """Temps lisible avec dixièmes : 2.54 → « 0:02.5 ». / Readable time with tenths."""
    tenths = int(max(seconds, 0) * 10 + 1e-6)
    return f"{tenths // 600}:{tenths // 10 % 60:02d}.{tenths % 10}"


# ------------------------------------------------------------------ sorties audio


class AudioBackend(Protocol):
    """Ce dont le lecteur a besoin pour faire du bruit. / What the player needs to make sound."""

    def play(self, wav: bytes) -> None: ...
    def stop(self) -> None: ...


class NullBackend:
    """Ne joue rien (systèmes sans winsound) : le lecteur fonctionne, en silence. / Plays nothing."""

    def play(self, wav: bytes) -> None:
        pass

    def stop(self) -> None:
        pass


class WinsoundBackend:
    """Lecture via winsound (Windows). Le WAV est écrit dans un fichier temporaire, car winsound refuse de
    jouer un contenu en mémoire de façon asynchrone. Deux fichiers en alternance évitent qu'un fichier
    encore en cours de lecture soit réécrit.
    """

    def __init__(self) -> None:
        import winsound  # n'existe que sous Windows
        self._winsound = winsound
        self._folder = Path(tempfile.mkdtemp(prefix="ts2mm_"))
        self._turn = 0
        atexit.register(self.close)

    def play(self, wav: bytes) -> None:
        self.stop()
        self._turn ^= 1
        path = self._folder / f"preview{self._turn}.wav"
        path.write_bytes(wav)
        try:
            self._winsound.PlaySound(str(path), self._winsound.SND_FILENAME | self._winsound.SND_ASYNC)
        except RuntimeError:
            pass  # format que Windows ne sait pas jouer : le lecteur continue, en silence

    def stop(self) -> None:
        try:
            self._winsound.PlaySound(None, self._winsound.SND_PURGE)
        except RuntimeError:
            pass

    def close(self) -> None:
        try:
            self.stop()
        finally:
            shutil.rmtree(self._folder, ignore_errors=True)


@functools.lru_cache(maxsize=1)
def default_backend() -> AudioBackend:
    """La sortie audio adaptée au système (une seule pour toute l'appli). / The audio output suited to the system."""
    if sys.platform == "win32":
        try:
            return WinsoundBackend()
        except (ImportError, OSError):
            pass
    return NullBackend()


# ------------------------------------------------------------------ lecteur

class PreviewPlayer:
    """Un lecteur pour UN son : lecture, pause, déplacement, fin. Machine à états sans Tkinter.
    One-sound player: play, pause, seek, finish. Tk-free state machine.

    États : "unavailable" (pas de son lisible), "stopped", "playing", "paused", "finished".
    Le son est un fichier (lu seulement quand on joue) ou un contenu en mémoire. Une seule sortie audio
    est partagée par tous les lecteurs : c'est à celui qui orchestre les lecteurs d'appeler `stop()`
    sur le précédent avant d'en démarrer un autre.
    """

    def __init__(self, backend: AudioBackend, clock: Callable[[], float] = time.perf_counter) -> None:
        self._backend = backend
        self._clock = clock
        self._source: bytes | Path | None = None
        self._info: WavInfo | None = None
        self._state = "unavailable"
        self._offset = 0.0     # position (s) au moment où la lecture a (re)démarré, ou position figée
        self._started = 0.0    # valeur de l'horloge au (re)démarrage

    # -------- lecture des informations
    @property
    def state(self) -> str:
        return self._state

    @property
    def duration(self) -> float:
        return self._info.duration if self._info else 0.0

    @property
    def position(self) -> float:
        """Position actuelle en secondes (se met à jour toute seule pendant la lecture)."""
        if self._state == "playing":
            return min(self._offset + (self._clock() - self._started), self.duration)
        return self._offset

    # -------- commandes
    def load(self, source: bytes | Path | None) -> None:
        """Charge un son (arrête la lecture en cours). None ou WAV illisible → « unavailable »."""
        self.stop()
        self._source = source
        self._info = read_wav_info(source) if source is not None else None
        self._state = "stopped" if self._info and self._info.duration > 0 else "unavailable"
        self._offset = 0.0

    def play(self) -> None:
        """Joue depuis la position courante (depuis le début si le son est terminé)."""
        if self._state == "unavailable" or self._source is None:
            return
        if self._state == "finished":
            self._offset = 0.0
        self._start_from(self._offset)

    def pause(self) -> None:
        if self._state == "playing":
            self._offset = self.position
            self._backend.stop()
            self._state = "paused"

    def toggle(self) -> None:
        """Lecture ↔ pause ; rejoue depuis le début si le son est terminé."""
        if self._state == "playing":
            self.pause()
        else:
            self.play()

    def seek(self, seconds: float) -> None:
        """Se place à `seconds` ; continue de jouer si le son jouait, sinon reste en pause."""
        if self._state == "unavailable":
            return
        seconds = min(max(seconds, 0.0), self.duration)
        if self._state == "playing":
            self._start_from(seconds)
        else:
            self._offset = seconds
            self._state = "paused" if seconds > 0 else "stopped"

    def stop(self) -> None:
        """Arrête et revient au début. / Stop and go back to the start."""
        if self._state in ("playing", "paused", "finished"):
            self._backend.stop()
            self._state = "stopped"
        self._offset = 0.0

    def update(self) -> str:
        """À appeler régulièrement pendant la lecture : détecte la fin du son. Renvoie l'état."""
        if self._state == "playing" and self._offset + (self._clock() - self._started) >= self.duration:
            self._offset = self.duration
            self._state = "finished"
        return self._state

    def _start_from(self, seconds: float) -> None:
        assert self._source is not None
        self._backend.play(slice_wav(self._source, seconds))
        self._offset = seconds
        self._started = self._clock()
        self._state = "playing"