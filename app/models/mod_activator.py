"""Activation / désactivation des mods dans le dossier du jeu. / Enabling/disabling mods in the game."""
from __future__ import annotations

import json
import os
import shutil
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from app.event_bus import EventBus, Events
from app.game_path_manager import GamePath_Manager
from app.models.errors import ModError
from app.models.mod import Mod
from app.models.mod_repository import ModRepository
from app.models.ngn import NgnError, apply_texture_patches
from app.models.resource_table import Resource, ResourceId, get_resources

INSTALLS_DIR = "_installs"        # mods/_installs/<installation>/ : état propre à chaque dossier d'installation du jeu
INSTALL_INFO = "install.json"     # dans ce dossier : {"path": chemin du jeu}, pour savoir à quelle installation il correspond

@dataclass
class _Task:
    """Ce qu'il faut écrire dans UN fichier du jeu. / What must be written into ONE game file."""

    owner: Resource                       # la ressource propriétaire du fichier (donne son chemin et sa sauvegarde)
    target: Path                          # fichier du jeu
    mode: str                             # "vanilla" | "provider" | "patched"
    provider: tuple[Mod, str] | None = None                       # (mod, chemin interne) du fichier entier qui remplace
    patches: list[tuple[str, Mod, str]] = field(default_factory=list)  # (texture, mod, chemin interne du BMP)


class ModActivator:
    """Fait en sorte que les fichiers du jeu reflètent l'ensemble des mods ACTIFS.
    Makes the game files reflect the whole set of ACTIVE mods.

    Principe (1.7.0) : pour chaque fichier du jeu concerné, on CALCULE son contenu final à partir de l'état
    souhaité (« quels mods seront actifs ? ») au lieu d'appliquer des changements un par un :
      - aucun mod ne le touche            → l'original (sauvegarde de mods/_vanilla) ;
      - un mod fournit le fichier entier  → ce fichier (« provider ») ;
      - des mods modifient des textures   → le fichier de base (provider, sinon l'original) dans lequel on
        remplace les textures demandées (« patched »).
    Ainsi, un mod de niveau complet et un mod d'écran de chargement peuvent être actifs ENSEMBLE sur le même NGN,
    dans n'importe quel ordre d'activation et de désactivation.

    Sauvegardes : avant d'écraser un fichier du jeu pour la première fois, l'original est copié dans
    mods/_vanilla/<catégorie>/<clé>.<ext> ; une sauvegarde existante n'est JAMAIS écrasée.
    Écriture en deux temps : tout est d'abord écrit sous un nom temporaire puis renommé d'un coup.
    """

    def __init__(self, repository: ModRepository, game_path_manager: GamePath_Manager, bus: EventBus) -> None:
        self._repo = repository
        self._game_path_manager = game_path_manager
        self._bus = bus
        self._table = get_resources()
        self._known_installs: set[str] = set()  # installations dont le dossier d'état est déjà prêt (évite de le revérifier)
    
    # ------------------------------------------------------- état (mods actifs)

    def _install_dir(self) -> Path | None:
        """Dossier d'état de l'installation COURANTE du jeu (mods actifs + sauvegardes d'originaux), ou None si le
        dossier du jeu n'est pas valide. State folder of the CURRENT game installation, or None.

        Chaque dossier d'installation du jeu a le sien : mods/_installs/<installation>/. On peut ainsi garder des mods actifs
        sur un jeu français, passer à un jeu russe où ils sont inactifs, puis retrouver l'état du jeu français.
        """
        install_id = self._game_path_manager.install_id()
        game_path = self._game_path_manager.get_path()
        if install_id is None or game_path is None:
            return None
        folder = self._repo.mods_dir / INSTALLS_DIR / install_id
        if install_id not in self._known_installs:
            if not folder.is_dir():
                folder.mkdir(parents=True, exist_ok=True)
                self._adopt_legacy_state(folder)
            try:
                (folder / INSTALL_INFO).write_text(json.dumps({"path": str(game_path)}, indent=2), encoding="utf-8")
            except OSError:
                pass  # simple information : son absence n'empêche rien
            self._known_installs.add(install_id)
        return folder

    def _adopt_legacy_state(self, folder: Path) -> None:
        """Anciennes versions : mods actifs et sauvegardes étaient communs à tout. La PREMIÈRE installation rencontrée
        les reprend (on suppose qu'ils viennent du jeu configuré). / Old versions kept one shared state: the first
        installation met adopts it.
        """
        legacy_state = self._repo.mods_dir / "active_mods.json"
        legacy_vanilla = self._repo.vanilla_dir
        try:
            if legacy_state.is_file():
                os.replace(legacy_state, folder / "active_mods.json")
            if legacy_vanilla.is_dir() and any(legacy_vanilla.iterdir()):
                shutil.move(str(legacy_vanilla), str(folder / "_vanilla"))
        except OSError:
            pass  # reprise impossible : cette installation repart de zéro (les anciennes données restent en place)

    def _state_path(self) -> Path | None:
        """Fichier des mods actifs de l'installation courante. / Active-mods file of the current installation."""
        folder = self._install_dir()
        return folder / "active_mods.json" if folder is not None else None

    def _vanilla_root(self) -> Path:
        """Dossier des sauvegardes d'originaux de l'installation courante. / Backups folder of the current installation."""
        folder = self._install_dir()
        if folder is None:
            raise ModError("errors.game_path_missing")
        return folder / "_vanilla"

    def _load_active_ids(self) -> list[str]:
        path = self._state_path()
        if path is None:
            return []  # pas de dossier de jeu valide : aucun mod actif
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return [str(mod_id) for mod_id in data.get("active", [])]
        except (OSError, json.JSONDecodeError, AttributeError):
            return []  # fichier absent ou illisible : aucun mod actif

    def _save_active_ids(self, ids: list[str]) -> None:
        path = self._state_path()
        if path is None:
            raise ModError("errors.game_path_missing")
        try:
            path.write_text(json.dumps({"active": ids}, indent=2), encoding="utf-8")
        except OSError as err:
            raise ModError("errors.write_failed", path=str(path), reason=str(err)) from err

    def _set_active(self, mod_id: str, active: bool) -> None:
        """Met à jour active_mods.json puis prévient les vues. / Update state, notify views."""
        ids = [i for i in self._load_active_ids() if i != mod_id]
        if active:
            ids.append(mod_id)
        self._save_active_ids(ids)
        self._bus.publish(Events.MOD_STATE_CHANGED, mod_id=mod_id)

    def is_active(self, mod_id: str) -> bool:
        """Ce mod est-il actif ? / Is this mod active?"""
        return mod_id in self._load_active_ids()

    def installs_where_active(self, mod_id: str) -> list[str]:
        """Chemins des AUTRES installations du jeu où ce mod est actif (l'installation courante est exclue).
        Paths of the OTHER game installations where this mod is active (the current one excluded).

        Sert à refuser de supprimer ou de renommer un mod dont les fichiers sont encore installés ailleurs.
        """
        current = self._install_dir()
        found: list[str] = []
        root = self._repo.mods_dir / INSTALLS_DIR
        try:
            folders = sorted(path for path in root.iterdir() if path.is_dir() and path != current)
        except OSError:
            return found
        for folder in folders:
            try:
                active = json.loads((folder / "active_mods.json").read_text(encoding="utf-8")).get("active", [])
            except (OSError, json.JSONDecodeError, AttributeError):
                continue
            if mod_id in active:
                try:
                    found.append(str(json.loads((folder / INSTALL_INFO).read_text(encoding="utf-8")).get("path", folder.name)))
                except (OSError, json.JSONDecodeError, AttributeError):
                    found.append(folder.name)
        return found

    def _active_mods(self) -> list[Mod]:
        """Les mods actifs, dans l'ordre d'activation (les archives disparues sont ignorées)."""
        by_id = {mod.mod_id: mod for mod in self._repo.list_mods()}
        return [by_id[mod_id] for mod_id in self._load_active_ids() if mod_id in by_id]

    def get_conflicts(self, mod: Mod, all_mods: list[Mod]) -> list[Mod]:
        """Mods ACTIFS (autres que `mod`) qui touchent au moins une ressource en commun.
        Active mods (other than `mod`) sharing at least one resource with it.
        """
        return self.get_resource_conflicts(mod.resource_ids, mod.mod_id, all_mods)

    def get_resource_conflicts(self, resource_ids: Iterable[ResourceId], exclude_id: str,
                               all_mods: list[Mod]) -> list[Mod]:
        """Mods actifs (sauf `exclude_id`) dont les ressources recoupent `resource_ids`.
        Active mods (except `exclude_id`) whose resources overlap `resource_ids`.
        """
        active_ids = set(self._load_active_ids())
        wanted = set(resource_ids)
        return [
            other for other in all_mods
            if other.mod_id != exclude_id and other.mod_id in active_ids and wanted & set(other.resource_ids)
        ]

    def exe_language(self) -> str | None:
        """Langue de l'exécutable du jeu (« fr_FR »…), ou None si elle n'est pas reconnue.
        Language of the game's executable (e.g. "fr_FR"), or None if not recognised.
        """
        return self._game_path_manager.exe_language

    def original_file(self, resource: Resource) -> Path | None:
        """Fichier ORIGINAL d'une ressource : la sauvegarde de cette installation si elle existe, sinon le fichier du jeu.
        None si aucun des deux n'est disponible. Sert à écouter le son d'origine avant de le remplacer.
        """
        game_path = self._game_path_manager.get_path()
        if game_path is None:
            return None
        backup = self._vanilla_root() / resource.vanilla_path
        if backup.is_file():
            return backup
        target = game_path / resource.game_path
        return target if target.is_file() else None

    # -------------------------------------------------------------- opérations

    def activate(self, mod: Mod) -> None:
        """Active le mod : les fichiers du jeu sont recalculés avec lui. / Enable the mod.

        Raises:
            ModError: chemin du jeu absent, archive illisible, écriture impossible…
        """
        active_after = [m for m in self._active_mods() if m.mod_id != mod.mod_id] + [mod]
        self._apply(self._owners(mod.resource_ids), active_after)
        self._set_active(mod.mod_id, True)

    def deactivate(self, mod: Mod) -> None:
        """Désactive le mod : les fichiers du jeu sont recalculés SANS lui (les autres mods actifs restent).
        Disable the mod: game files are recomputed WITHOUT it (other active mods stay).

        Raises:
            ModError: chemin du jeu absent, sauvegarde manquante, écriture impossible…
        """
        active_after = [m for m in self._active_mods() if m.mod_id != mod.mod_id]
        self._apply(self._owners(mod.resource_ids), active_after)
        self._set_active(mod.mod_id, False)

    def check_replace(self, old_mod: Mod, new_resources: Iterable[ResourceId]) -> None:
        """Vérifie, AVANT d'enregistrer, que `replace_active` pourra réussir (sans rien modifier).
        Check, BEFORE saving, that `replace_active` will succeed (changing nothing).
        """
        game_path = self._require_game_path()
        owners = self._owners(old_mod.resource_ids) | self._owners(new_resources)
        for owner_id in owners:
            owner = self._table.by_id(owner_id)
            target = game_path / owner.game_path
            if not target.parent.is_dir():
                raise ModError("errors.level_folder_missing", folder=str(target.parent))
            if not self._vanilla_file(owner).is_file() and not target.is_file():
                raise ModError("errors.game_file_missing", file=owner.game_path.as_posix())

    def replace_active(self, old_mod: Mod, new_mod: Mod) -> None:
        """Applique au jeu la nouvelle version d'un mod ACTIF et le garde actif.
        Apply the new version of an ACTIVE mod to the game and keep it active.

        Les fichiers touchés par l'ancienne OU la nouvelle version sont recalculés avec la nouvelle version
        (les ressources retirées retrouvent donc leur original). L'identifiant actif est remplacé
        (il change si le nom ou l'auteur a changé).
        """
        active_after = [m for m in self._active_mods() if m.mod_id not in (old_mod.mod_id, new_mod.mod_id)] + [new_mod]
        self._apply(self._owners(old_mod.resource_ids) | self._owners(new_mod.resource_ids), active_after)
        ids = [i for i in self._load_active_ids() if i not in (old_mod.mod_id, new_mod.mod_id)]
        ids.append(new_mod.mod_id)
        self._save_active_ids(ids)
        self._bus.publish(Events.MOD_STATE_CHANGED, mod_id=new_mod.mod_id)

    # ----------------------------------------------------------- cœur du travail

    def _owners(self, resource_ids: Iterable[ResourceId]) -> set[ResourceId]:
        """Fichiers du jeu à recalculer (désignés par leur ressource « propriétaire »).
        Une ressource fichier entier → elle-même ; une ressource patch → les fichiers de `patch_targets`.
        """
        owners: set[ResourceId] = set()
        for resource_id in resource_ids:
            owners.update(self._table.by_id(resource_id).patch_targets)
        return owners

    def _vanilla_file(self, owner: Resource) -> Path:
        return self._vanilla_root() / owner.vanilla_path

    def _plan(self, game_path: Path, owners: set[ResourceId], active_after: list[Mod]) -> list[_Task]:
        """Pour chaque fichier concerné : que doit-il contenir une fois `active_after` actifs ?"""
        tasks = []
        for owner_id in sorted(owners):
            owner = self._table.by_id(owner_id)
            provider = None
            if not owner.is_patch:  # une ressource patch n'a pas de « fichier entier » fourni par un mod
                provider = next(((m, m.all_resources[owner_id]) for m in active_after if owner_id in m.all_resources), None)
            patches = []
            for mod in active_after:
                for resource_id, member in mod.all_resources.items():
                    resource = self._table.by_id(resource_id)
                    if resource.is_patch and owner_id in resource.patch_targets:
                        patches.append((resource.patch_rule.texture, mod, member))
            mode = "patched" if patches else ("provider" if provider else "vanilla")
            tasks.append(_Task(owner, game_path / owner.game_path, mode, provider, patches))
        return tasks

    def _preflight(self, tasks: list[_Task]) -> None:
        """Toutes les vérifications, sans rien modifier. / All checks, changing nothing."""
        for task in tasks:
            if not task.target.parent.is_dir():  # sinon ce n'est pas le bon dossier de jeu
                raise ModError("errors.level_folder_missing", folder=str(task.target.parent))
            vanilla = self._vanilla_file(task.owner)
            if task.mode == "vanilla" and not vanilla.is_file():  # restaurer exige une sauvegarde
                raise ModError("errors.vanilla_missing", file=vanilla.relative_to(self._vanilla_root()).as_posix())
            if task.mode != "vanilla" and not vanilla.is_file() and not task.target.is_file():
                # modifier exige de pouvoir sauvegarder l'original (ou d'en avoir déjà une)
                raise ModError("errors.game_file_missing", file=task.owner.game_path.as_posix())

    def _apply(self, owners: set[ResourceId], active_after: list[Mod]) -> None:
        """Recalcule et écrit les fichiers `owners` pour l'état `active_after` (en deux temps).
        Recompute and write the `owners` files for the `active_after` state (two-phase).
        """
        game_path = self._require_game_path()
        tasks = self._plan(game_path, owners, active_after)
        self._preflight(tasks)

        staged: list[tuple[Path, Path]] = []  # (copie temporaire, destination)
        try:
            # 1) Sauvegarde des originaux qui vont être modifiés (sans rien écraser côté jeu).
            for task in tasks:
                if task.mode != "vanilla":
                    self._backup_if_needed(task.owner, task.target)
            # 2) Contenu final de chaque fichier, écrit sous un nom temporaire.
            for task in tasks:
                temp = self._temp_name(task.target)
                staged.append((temp, task.target))
                self._write_content(task, temp)
            # 3) Seulement maintenant, on met tout en place d'un coup.
            for temp, target in staged:
                os.replace(temp, target)
        except ModError:
            self._discard(staged)
            raise
        except (zipfile.BadZipFile, zlib.error, EOFError) as err:  # données d'une archive abîmées
            self._discard(staged)
            raise ModError("errors.archive_corrupt", file="", reason=str(err)) from err
        except OSError as err:  # écriture ou lecture de fichier impossible
            self._discard(staged)
            raise ModError("errors.write_failed", path=str(game_path), reason=str(err)) from err

    def _write_content(self, task: _Task, temp: Path) -> None:
        """Écrit dans `temp` le contenu final du fichier décrit par `task`. / Write the final content."""
        vanilla = self._vanilla_file(task.owner)
        if task.mode == "vanilla":
            shutil.copyfile(vanilla, temp)  # copie par blocs
        elif task.mode == "provider":
            mod, member = task.provider
            with zipfile.ZipFile(mod.archive_path) as archive:
                self._copy_from_archive(archive, mod, member, temp)
        else:  # "patched" : fichier de base, puis remplacement des textures demandées
            if task.provider:
                mod, member = task.provider
                base = self._read_member(mod, member)
            else:
                base = vanilla.read_bytes()
            patches = [(texture, self._read_member(mod, member)) for texture, mod, member in task.patches]
            try:
                temp.write_bytes(apply_texture_patches(base, patches))
            except NgnError as err:
                raise ModError("errors.ngn_invalid", file=task.target.name, reason=str(err)) from err

    def _backup_if_needed(self, owner: Resource, target: Path) -> None:
        """Garde l'original du jeu dans mods/_vanilla, s'il n'y est pas déjà. / Back up the original."""
        vanilla = self._vanilla_file(owner)
        if vanilla.is_file():
            return  # déjà sauvegardé : on ne touche JAMAIS à une sauvegarde existante
        vanilla.parent.mkdir(parents=True, exist_ok=True)
        temp = self._temp_name(vanilla)
        try:
            shutil.copyfile(target, temp)
            os.replace(temp, vanilla)
        except OSError as err:
            temp.unlink(missing_ok=True)
            raise ModError("errors.write_failed", path=str(vanilla), reason=str(err)) from err

    # ------------------------------------------------------------------ outils

    def _require_game_path(self) -> Path:
        game_path = self._game_path_manager.get_path()
        if game_path is None:
            raise ModError("errors.game_path_missing")
        return game_path

    @staticmethod
    def _temp_name(target: Path) -> Path:
        return target.with_name(target.name + ".tmp")

    @staticmethod
    def _read_member(mod: Mod, member: str) -> bytes:
        """Contenu d'un (petit) fichier de l'archive d'un mod. / Content of a (small) archive file."""
        try:
            with zipfile.ZipFile(mod.archive_path) as archive:
                return archive.read(member)
        except KeyError as err:
            raise ModError("errors.read_failed", file=mod.archive_path.name, member=member) from err
        except (zipfile.BadZipFile, zlib.error, EOFError) as err:
            raise ModError("errors.archive_corrupt", file=mod.archive_path.name, reason=str(err)) from err

    @staticmethod
    def _copy_from_archive(archive: zipfile.ZipFile, mod: Mod, member: str, destination: Path) -> None:
        """Extrait UN fichier de l'archive vers `destination`, en flux. / Stream one file out of the archive."""
        try:
            source = archive.open(member)
        except KeyError as err:
            raise ModError("errors.read_failed", file=mod.archive_path.name, member=member) from err
        try:
            with source, open(destination, "wb") as output:
                shutil.copyfileobj(source, output)
        except (zipfile.BadZipFile, zlib.error, EOFError) as err:  # données de l'archive abîmées
            raise ModError("errors.archive_corrupt", file=mod.archive_path.name, reason=str(err)) from err

    @staticmethod
    def _discard(staged: list[tuple[Path, Path]]) -> None:
        """Supprime les copies temporaires après un échec. / Remove temp copies after a failure."""
        for temp, _target in staged:
            temp.unlink(missing_ok=True)