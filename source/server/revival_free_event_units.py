"""Pure verified free event unit policy, receipts, and immutable read model.

The command adapter (`revival_mail_commands`) owns master validation, collision
checking, delivery, and atomic persistence. Queries import only this module and
never load `player_state` or `capture_server`.
"""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

from replay_calendar import read_anchor
import revival_mail_rewards as mail_rewards

RECEIPTS_KEY = 'exvius_free_event_units'
DEFAULT_CATALOGUE_PATH = Path(__file__).with_name('content').joinpath('free_event_units.json')

TITLE_PREFIX = 'Free event unit: '
MESSAGE = 'A free event unit from the original game. Claim this gift to add the unit to your roster.'
ICON_TYPE = 0
ATTACH_TYPE = 1


@dataclass(frozen=True)
class FreeEventUnitEntry:
    """Immutable catalogue record for one verified free event unit mail."""

    unit: str
    root: str
    name: str
    mail_id: str
    acquisition: str = ''
    source: str = ''


def _is_canonical_positive_id(value: object) -> bool:
    return (isinstance(value, str) and value.isascii() and value.isdigit()
            and str(int(value)) == value and int(value) > 0)


def _load_catalogue(path: Path) -> tuple[FreeEventUnitEntry, ...]:
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(doc, dict):
            raise ValueError('catalogue must be a JSON object')
        rows = doc['units']
        if not isinstance(rows, list) or not rows:
            raise ValueError('the pinned free event unit catalogue is empty')
        entries: list[FreeEventUnitEntry] = []
        seen_roots: set[str] = set()
        seen_mail_ids: set[str] = set()
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError('each catalogue entry must be an object')
            unit = row['unit']
            root = row['root']
            mail_id = row['mail_id']
            name = row['name']
            acquisition = row.get('acquisition', '')
            source = row.get('source', '')
            if not _is_canonical_positive_id(unit) or not _is_canonical_positive_id(root):
                raise ValueError('unit and root IDs must be canonical positive numeric strings')
            if not _is_canonical_positive_id(mail_id):
                raise ValueError('mail_id must be a canonical positive numeric string')
            if not isinstance(name, str) or not name:
                raise ValueError('unit name must be a non-empty string')
            if not isinstance(acquisition, str) or not isinstance(source, str):
                raise ValueError('acquisition and source must be strings')
            if root in seen_roots:
                raise ValueError(f'duplicate free event unit root: {root}')
            if mail_id in seen_mail_ids:
                raise ValueError(f'duplicate free event unit mail_id: {mail_id}')
            seen_roots.add(root)
            seen_mail_ids.add(mail_id)
            entries.append(FreeEventUnitEntry(
                unit=unit,
                root=root,
                name=name,
                mail_id=mail_id,
                acquisition=acquisition,
                source=source,
            ))
        return tuple(entries)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Invalid pinned free event unit metadata: {exc}') from exc


@lru_cache(maxsize=1)
def _default_catalogue() -> tuple[FreeEventUnitEntry, ...]:
    return _load_catalogue(DEFAULT_CATALOGUE_PATH)


def catalogue(*, path: Path | None = None) -> tuple[FreeEventUnitEntry, ...]:
    """Return the validated immutable free event unit catalogue."""
    if path is None:
        return _default_catalogue()
    return _load_catalogue(path)


catalogue.cache_clear = _default_catalogue.cache_clear


def read_receipts(data) -> dict[str, bool]:
    """Validate `exvius_free_event_units` independently of `ios_mail_rewards`."""
    if RECEIPTS_KEY not in data:
        return {}
    raw = data[RECEIPTS_KEY]
    if not isinstance(raw, dict):
        raise ValueError('Invalid iOS free event unit receipts: must be an object.')
    for root, issued in raw.items():
        if not _is_canonical_positive_id(root):
            raise ValueError('Invalid iOS free event unit receipts: keys must be canonical positive numeric root IDs.')
        if type(issued) is not bool:
            raise ValueError('Invalid iOS free event unit receipts: values must be booleans.')
    return dict(raw)


def is_enabled(data) -> bool:
    """Return whether free event unit delivery is enabled for this campaign."""
    state = mail_rewards.read_state(data)
    if state is None:
        return False
    return state['settings'].get('free_event_units', True)


def plan(data, *, entries: tuple[FreeEventUnitEntry, ...] | None = None) -> tuple[FreeEventUnitEntry, ...]:
    """Return undelivered verified free event units without mutating state."""
    receipts = read_receipts(data)
    saved = read_anchor(data)
    if not is_enabled(data) or saved is None:
        return ()
    selected = catalogue() if entries is None else entries
    return tuple(entry for entry in selected if not receipts.get(entry.root))
