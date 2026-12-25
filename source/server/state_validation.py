"""Pure canonical player-state metadata validation (stdlib-only, no I/O or engine imports)."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class SaveMetadataResult:
    """Immutable result of validating canonical save metadata."""

    valid: bool
    error: str | None = None

    def __post_init__(self) -> None:
        if type(self.valid) is not bool:
            raise ValueError('SaveMetadataResult.valid must be a bool.')
        if self.valid and self.error is not None:
            raise ValueError('SaveMetadataResult cannot include an error when valid is True.')
        if not self.valid and (not isinstance(self.error, str) or not self.error.strip()):
            raise ValueError('SaveMetadataResult requires a non-empty error string when valid is False.')


@runtime_checkable
class SaveMetadataValidator(Protocol):
    """Pure, non-mutating, non-throwing canonical save metadata validator."""

    def validate(self, data: object) -> SaveMetadataResult: ...


class CanonicalSaveMetadataValidator:
    """Validates top-level save mapping, `meta` mapping, and `meta.overlay` list of strings."""

    def validate(self, data: object) -> SaveMetadataResult:
        if not isinstance(data, Mapping):
            return SaveMetadataResult(False, 'The player save must be a JSON object.')
        if 'meta' not in data:
            return SaveMetadataResult(True)
        meta = data['meta']
        if not isinstance(meta, Mapping):
            return SaveMetadataResult(False, "Invalid canonical save metadata: 'meta' must be an object.")
        if 'overlay' not in meta:
            return SaveMetadataResult(True)
        overlay = meta['overlay']
        if not isinstance(overlay, list):
            return SaveMetadataResult(
                False,
                "Invalid canonical save metadata: 'meta.overlay' must be a list of strings.",
            )
        if not all(isinstance(entry, str) for entry in overlay):
            return SaveMetadataResult(
                False,
                "Invalid canonical save metadata: 'meta.overlay' must contain only strings.",
            )
        return SaveMetadataResult(True)


DEFAULT_METADATA_VALIDATOR = CanonicalSaveMetadataValidator()


def require_valid_metadata(data: object, validator: SaveMetadataValidator | None = None) -> None:
    """Validate canonical save metadata and raise ValueError on failure."""
    active = DEFAULT_METADATA_VALIDATOR if validator is None else validator
    result = active.validate(data)
    if not result.valid:
        raise ValueError(result.error)
