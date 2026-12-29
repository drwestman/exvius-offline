"""Pure Adventurer Story milestone policy, receipts, and immutable read model.

The command adapter (`revival_mail_commands`) owns creditability validation,
collision checking, delivery, and atomic persistence. Queries import only this
module and never load `player_state` or `capture_server`.
"""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

from replay_calendar import read_anchor
import revival_mail_rewards as mail_rewards

RECEIPTS_KEY = 'exvius_adventurer_story_rewards'
MAIL_ID_BASE = 960000000000
TITLE_PREFIX = 'Adventurer Story: '
ICON_TYPE = 2
ATTACH_TYPE = 1
DEFAULT_CATALOGUE_PATH = Path(__file__).with_name('content').joinpath('adventurer_story.json')
CURRENCY_KINDS = frozenset({30, 9990})


@dataclass(frozen=True)
class StoryMilestoneEntry:
    """Immutable catalogue record for one Adventurer Story material milestone."""

    mission: str
    quest: str
    season_id: int
    season_name: str
    mail_id: str
    materials: tuple[tuple[int, int, int], ...]


def _is_canonical_positive_id(value: object) -> bool:
    return (isinstance(value, str) and value.isascii() and value.isdigit()
            and str(int(value)) == value and int(value) > 0)


def _is_canonical_nonnegative_id(value: object) -> bool:
    return (isinstance(value, str) and value.isascii() and value.isdigit()
            and str(int(value)) == value and int(value) >= 0)


def _parse_materials(raw_materials: object) -> tuple[tuple[int, int, int], ...]:
    if not isinstance(raw_materials, list) or not raw_materials:
        raise ValueError('materials must be a non-empty list')
    parsed: list[tuple[int, int, int]] = []
    for row in raw_materials:
        if not isinstance(row, dict):
            raise ValueError('each material row must be an object')
        kind = row['kind']
        raw_id = row['id']
        count = row['count']
        if type(kind) is not int or kind <= 0:
            raise ValueError('material kind must be a positive integer')
        if kind in CURRENCY_KINDS:
            if not _is_canonical_nonnegative_id(raw_id):
                raise ValueError('currency material id must be a canonical non-negative numeric string')
        else:
            if not _is_canonical_positive_id(raw_id):
                raise ValueError('material id must be a canonical positive numeric string')
        if type(count) is not int or count <= 0:
            raise ValueError('material count must be a positive integer')
        parsed.append((kind, int(raw_id), count))
    return tuple(parsed)


def _load_catalogue(path: Path) -> tuple[StoryMilestoneEntry, ...]:
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(doc, dict):
            raise ValueError('catalogue must be a JSON object')
        seasons = doc['seasons']
        if not isinstance(seasons, list) or not seasons:
            raise ValueError('the pinned Adventurer Story catalogue has no seasons')
        entries: list[StoryMilestoneEntry] = []
        seen_missions: set[str] = set()
        seen_mail_ids: set[str] = set()
        for season in seasons:
            if not isinstance(season, dict):
                raise ValueError('each season entry must be an object')
            season_id = season['id']
            season_name = season['name']
            milestones = season['milestones']
            if type(season_id) is not int or season_id <= 0:
                raise ValueError('season id must be a positive integer')
            if not isinstance(season_name, str) or not season_name:
                raise ValueError('season name must be a non-empty string')
            if not isinstance(milestones, list):
                raise ValueError('season milestones must be a list')
            for row in milestones:
                if not isinstance(row, dict):
                    raise ValueError('each milestone entry must be an object')
                if 'materials' not in row or row['materials'] is None:
                    continue
                raw_materials = row['materials']
                if not isinstance(raw_materials, list):
                    raise ValueError('milestone materials must be a list')
                if not raw_materials:
                    continue
                mission = row['mission']
                quest = row['quest']
                if not _is_canonical_positive_id(mission):
                    raise ValueError('mission ID must be a canonical positive numeric string')
                if not isinstance(quest, str) or not quest.strip():
                    raise ValueError('quest title must be a non-empty string')
                if mission in seen_missions:
                    raise ValueError(f'duplicate Adventurer Story material milestone mission: {mission}')
                materials = _parse_materials(raw_materials)
                mail_id = str(MAIL_ID_BASE + int(mission))
                if mail_id in seen_mail_ids:
                    raise ValueError(f'duplicate Adventurer Story mail_id: {mail_id}')
                seen_missions.add(mission)
                seen_mail_ids.add(mail_id)
                entries.append(StoryMilestoneEntry(
                    mission=mission,
                    quest=quest,
                    season_id=season_id,
                    season_name=season_name,
                    mail_id=mail_id,
                    materials=materials,
                ))
        if not entries:
            raise ValueError('the pinned Adventurer Story catalogue has no material milestones')
        return tuple(entries)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Invalid pinned Adventurer Story metadata: {exc}') from exc


@lru_cache(maxsize=1)
def _default_catalogue() -> tuple[StoryMilestoneEntry, ...]:
    return _load_catalogue(DEFAULT_CATALOGUE_PATH)


def catalogue(*, path: Path | None = None) -> tuple[StoryMilestoneEntry, ...]:
    """Return the validated immutable Adventurer Story material milestone catalogue."""
    if path is None:
        return _default_catalogue()
    return _load_catalogue(path)


catalogue.cache_clear = _default_catalogue.cache_clear


def read_receipts(data) -> dict[str, bool]:
    """Validate `exvius_adventurer_story_rewards` independently of `ios_mail_rewards`."""
    if RECEIPTS_KEY not in data:
        return {}
    raw = data[RECEIPTS_KEY]
    if not isinstance(raw, dict):
        raise ValueError('Invalid iOS Adventurer Story receipts: must be an object.')
    for mission, issued in raw.items():
        if not _is_canonical_positive_id(mission):
            raise ValueError(
                'Invalid iOS Adventurer Story receipts: keys must be canonical positive numeric mission IDs.')
        if type(issued) is not bool:
            raise ValueError('Invalid iOS Adventurer Story receipts: values must be booleans.')
    return dict(raw)


def is_enabled(data) -> bool:
    """Return whether Adventurer Story milestone delivery is enabled for this campaign."""
    state = mail_rewards.read_state(data)
    if state is None:
        return False
    return state['settings'].get('adventurer_story_rewards', True)


def plan(data, *, entries: tuple[StoryMilestoneEntry, ...] | None = None) -> tuple[StoryMilestoneEntry, ...]:
    """Return cleared undelivered Adventurer Story material milestones without mutating state."""
    receipts = read_receipts(data)
    saved = read_anchor(data)
    if not is_enabled(data) or saved is None:
        return ()
    progress = data.get('progress')
    raw_cleared = progress.get('cleared_missions') if isinstance(progress, dict) else None
    cleared = {str(m) for m in (raw_cleared or ())}
    if not cleared:
        return ()
    selected = catalogue() if entries is None else entries
    return tuple(entry for entry in selected if entry.mission in cleared and not receipts.get(entry.mission))
