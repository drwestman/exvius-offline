"""Stateless copy-on-write helpers for single-group reply projections."""
from contextlib import contextmanager
from contextvars import ContextVar
import copy
from typing import Any, Iterator, Protocol

_SCALAR_TYPES = (str, int, float, bool, type(None))


def _clone_row(row: Any) -> Any:
    if type(row) is dict:
        for value in row.values():
            if type(value) not in _SCALAR_TYPES:
                return copy.deepcopy(row)
        return dict(row)
    return copy.deepcopy(row)


def _clone_group_value(value: Any) -> Any:
    if type(value) is list:
        return [_clone_row(row) for row in value]
    return copy.deepcopy(value)


class GroupCloner(Protocol):
    """Narrow copy-on-write strategy for single-group reply projections."""

    def clone_spec(self, spec: dict[str, Any], *groups: str) -> dict[str, Any]:
        """Return a new reply mapping with private copies of the named groups."""
        ...

    def replace_group(self, spec: dict[str, Any], group: str, rows: Any) -> dict[str, Any]:
        """Return a new reply mapping with `group` set to a private copy of `rows`."""
        ...


class TargetedGroupCloner:
    """Shallow-copy the outer reply mapping and clone only the targeted group(s)."""

    def clone_spec(self, spec: dict[str, Any], *groups: str) -> dict[str, Any]:
        out = dict(spec)
        for group in groups:
            if group in out:
                out[group] = _clone_group_value(out[group])
        return out

    def replace_group(self, spec: dict[str, Any], group: str, rows: Any) -> dict[str, Any]:
        out = dict(spec)
        out[group] = _clone_group_value(rows)
        return out


class DeepCopyGroupCloner:
    """Full-spec deep-copy reference oracle for parity verification."""

    def clone_spec(self, spec: dict[str, Any], *groups: str) -> dict[str, Any]:
        del groups
        return copy.deepcopy(spec)

    def replace_group(self, spec: dict[str, Any], group: str, rows: Any) -> dict[str, Any]:
        out = copy.deepcopy(spec)
        out[group] = copy.deepcopy(rows)
        return out


TARGETED_CLONER = TargetedGroupCloner()
_ACTIVE_CLONER: ContextVar[GroupCloner] = ContextVar('reply_projection_active_cloner', default=TARGETED_CLONER)


def active_cloner(cloner: GroupCloner | None = None) -> GroupCloner:
    """Return the explicit cloner if supplied, else the context-local active cloner."""
    return cloner if cloner is not None else _ACTIVE_CLONER.get()


@contextmanager
def using_cloner(cloner: GroupCloner) -> Iterator[GroupCloner]:
    """Temporarily override the active GroupCloner in the current context."""
    token = _ACTIVE_CLONER.set(cloner)
    try:
        yield cloner
    finally:
        _ACTIVE_CLONER.reset(token)


def clone_spec(spec: dict[str, Any], *groups: str, cloner: GroupCloner | None = None) -> dict[str, Any]:
    """Clone `spec` and only the named `groups` using the resolved GroupCloner."""
    return active_cloner(cloner).clone_spec(spec, *groups)


def replace_group(spec: dict[str, Any], group: str, rows: Any,
                  cloner: GroupCloner | None = None) -> dict[str, Any]:
    """Clone `spec` and assign a private copy of `rows` to `group`."""
    return active_cloner(cloner).replace_group(spec, group, rows)
