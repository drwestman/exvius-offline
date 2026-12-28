"""Contained atomic save-file staging (stdlib-only, no engine or query imports)."""
from __future__ import annotations

import errno
import os
from pathlib import Path
import tempfile
from typing import Callable, Protocol, runtime_checkable

_IGNORED_DIR_FSYNC_ERRNOS = frozenset({
    errno.EINVAL,
    errno.ENOTSUP,
    errno.EBADF,
    errno.EACCES,
})


@runtime_checkable
class SaveFileStager(Protocol):
    """Narrow command-side seam for atomically publishing serialized save text.

    Contract:
    - Raise ``OSError`` or ``ValueError`` on any pre-publication failure,
      leaving the target untouched and removing any staging file.
    - Return ``None`` once atomic replacement has committed.
    """

    def write_text_atomic(self, path: str | os.PathLike[str], content: str) -> None: ...


def _default_sync_dir(directory: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    fd = os.open(directory, flags)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class AtomicSaveStager:
    """Unique ``mkstemp`` stager with target/parent/root symlink containment.

    Pre-existing sibling ``<save>.tmp`` symlinks are never opened, followed, or
    modified. ``os.replace`` is the commit boundary; post-replace directory
    ``fsync`` failures are logged rather than raised so callers never discard
    in-memory state after disk publication has already committed.
    """

    def __init__(
        self,
        *,
        allowed_root: str | os.PathLike[str] | None = None,
        mkstemp: Callable[..., tuple[int, str]] = tempfile.mkstemp,
        fsync: Callable[[int], None] = os.fsync,
        replace: Callable[[str | os.PathLike[str], str | os.PathLike[str]], None] = os.replace,
        sync_dir: Callable[[Path], None] | None = None,
    ) -> None:
        self.allowed_root: Path | None = (
            Path(allowed_root).resolve() if allowed_root is not None else None
        )
        self._mkstemp = mkstemp
        self._fsync = fsync
        self._replace = replace
        self._sync_dir = _default_sync_dir if sync_dir is None else sync_dir

    def __deepcopy__(self, _memo: dict) -> "AtomicSaveStager":
        return self

    def _validate_target(self, path: str | os.PathLike[str]) -> tuple[Path, Path]:
        raw = os.fspath(path)
        if not raw:
            raise ValueError("Save path must not be empty.")
        # Normalize lexically (handles bare relative filenames like "bare.json")
        # without resolving symlinks on the target or its parent directory.
        target = Path(os.path.abspath(raw))
        parent = target.parent

        if target.is_symlink():
            raise ValueError(f"Refusing to save through symlinked target: {target}")
        if parent.is_symlink():
            raise ValueError(f"Refusing to save inside symlinked directory: {parent}")

        allowed = self.allowed_root
        if allowed is not None:
            current = parent
            while True:
                if current.is_symlink():
                    resolved_current = current.resolve()
                    if not (allowed.is_relative_to(resolved_current) and resolved_current != allowed):
                        raise ValueError(f"Refusing to save through symlinked ancestor: {current}")
                if current.parent == current:
                    break
                current = current.parent

            resolved_parent = parent.resolve()
            if not resolved_parent.is_relative_to(allowed):
                raise ValueError(f"Save directory escapes allowed root {allowed}: {parent}")
            resolved_target = resolved_parent / target.name
            if not resolved_target.is_relative_to(allowed):
                raise ValueError(f"Save path escapes allowed root {allowed}: {target}")
        return target, parent

    def write_text_atomic(self, path: str | os.PathLike[str], content: str) -> None:
        target, parent = self._validate_target(path)
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)

        # Re-check after directory creation in case an existing symlink appeared.
        if target.is_symlink():
            raise ValueError(f"Refusing to save through symlinked target: {target}")
        if parent.is_symlink():
            raise ValueError(f"Refusing to save inside symlinked directory: {parent}")
        if self.allowed_root is not None and not parent.resolve().is_relative_to(self.allowed_root):
            raise ValueError(f"Save directory escapes allowed root {self.allowed_root}: {parent}")

        fd, tmp_name = self._mkstemp(prefix=f".{target.name}.tmp-", dir=str(parent))
        tmp_path = Path(tmp_name)
        replaced = False
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(content)
                stream.flush()
                self._fsync(stream.fileno())
            self._replace(tmp_path, target)
            replaced = True
        finally:
            if not replaced:
                try:
                    tmp_path.unlink()
                except FileNotFoundError:
                    pass

        try:
            self._sync_dir(parent)
        except OSError as exc:
            if exc.errno not in _IGNORED_DIR_FSYNC_ERRNOS:
                print(
                    f"state: warning: directory sync failed after saving {target} ({exc!r})",
                    flush=True,
                )


DEFAULT_SAVE_STAGER = AtomicSaveStager()
