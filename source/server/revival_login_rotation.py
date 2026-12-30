"""Pure iOS 28-day login rotation and annual holiday gift policy.

Reads the `rotation` section of `source/server/login_calendar.json` without
mutating it. The command adapter (`revival_mail_commands`) owns attachment
validation, collision checking, delivery, and atomic persistence. Queries
import only this module and never load `player_state` or `capture_server`.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
import json
from pathlib import Path
import re
from types import MappingProxyType
from zoneinfo import ZoneInfo

from replay_calendar import read_anchor
import revival_mail_rewards as mail_rewards

RECEIPTS_KEY = 'exvius_holiday_gifts'
MAIL_ID_BASE = 950000000000
DAILY_MAIL_ID_BASE = 951000000000
DEFAULT_CALENDAR_PATH = Path(__file__).with_name('login_calendar.json')

HOLIDAY_ORDER = (
    'new_year',
    'valentine',
    'easter',
    'halloween',
    'thanksgiving',
    'christmas',
)
FIXED_HOLIDAYS = frozenset({'new_year', 'valentine', 'halloween', 'christmas'})
MOVABLE_HOLIDAYS = frozenset({'easter', 'thanksgiving'})
_FIXED_DATES = {
    'new_year': (1, 1),
    'valentine': (2, 14),
    'halloween': (10, 31),
    'christmas': (12, 25),
}

ICON_TYPE = 2
ATTACH_TYPE = 1

_ALL_DAYS = frozenset(str(day) for day in range(1, 29))
_MONTH_KEYS = tuple(f'{month:02d}' for month in range(1, 13))
_RECEIPT_RE = re.compile(r'^\d{4}:(' + '|'.join(HOLIDAY_ORDER) + r')$')
_DATE_RE = re.compile(r'^(\d{2})-(\d{2})$')
_PERIOD_RE = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')


@dataclass(frozen=True)
class HolidayEntry:
    """Immutable holiday gift record from `login_calendar.json['rotation']`."""

    key: str
    index: int
    fixed_date: str | None
    title: str
    message: str
    gifts: tuple[tuple[int, int, int], ...]


@dataclass(frozen=True)
class RotationCalendar:
    """Immutable validated monthly login rotation and holiday gift schedule."""

    shared_days: Mapping[str, tuple[int, int, int]]
    monthly_days: Mapping[str, Mapping[str, tuple[int, int, int]]]
    holidays: tuple[HolidayEntry, ...]


@dataclass(frozen=True)
class HolidayGrant:
    """One due annual holiday gift mail to be staged atomically."""

    key: str
    receipt_key: str
    mail_id: str
    title: str
    message: str
    items: tuple[tuple[int, int, int], ...]


def _validate_triple(raw: object, label: str) -> tuple[int, int, int]:
    if not isinstance(raw, (list, tuple)) or len(raw) != 3:
        raise ValueError(f'{label} must be a [kind, id, count] triple')
    kind, item_id, count = raw
    if any(type(value) is not int for value in (kind, item_id, count)):
        raise ValueError(f'{label} values must be integers')
    if kind < 0 or item_id < 0 or count <= 0:
        raise ValueError(f'{label} must have nonnegative kind/id and positive count')
    return (kind, item_id, count)


def _validate_day_map(raw: object, label: str) -> dict[str, tuple[int, int, int]]:
    if not isinstance(raw, dict):
        raise ValueError(f'{label} must be a JSON object')
    out: dict[str, tuple[int, int, int]] = {}
    for day_key, value in raw.items():
        if not isinstance(day_key, str) or day_key not in _ALL_DAYS:
            raise ValueError(f'{label} contains invalid day key: {day_key!r}')
        out[day_key] = _validate_triple(value, f'{label}[{day_key}]')
    return out


def _validate_mmdd(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f'{label} must be an MM-DD string')
    match = _DATE_RE.fullmatch(value)
    if match is None:
        raise ValueError(f'{label} must be formatted as MM-DD')
    month, day = int(match.group(1)), int(match.group(2))
    try:
        date(2001, month, day)
    except ValueError as exc:
        raise ValueError(f'{label} is not a valid calendar date: {value}') from exc
    return value


def _gregorian_easter(year: int) -> date:
    """Anonymous Gregorian (Meeus/Jones/Butcher) algorithm for Easter Sunday."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


def _us_thanksgiving(year: int) -> date:
    """Return the fourth Thursday of November for the given year."""
    first = date(year, 11, 1)
    return first + timedelta(days=(3 - first.weekday()) % 7 + 21)


def holiday_date(key: str, year: int) -> date:
    """Resolve the calendar date of a configured holiday for a given year."""
    if type(year) is not int or not 1 <= year <= 9999:
        raise ValueError(f'Invalid holiday year: {year!r}')
    if key == 'easter':
        return _gregorian_easter(year)
    if key == 'thanksgiving':
        return _us_thanksgiving(year)
    if key in _FIXED_DATES:
        month, day = _FIXED_DATES[key]
        return date(year, month, day)
    raise ValueError(f'Unknown holiday key: {key!r}')


def mail_id_for(year: int, entry_index: int) -> str:
    """Return the deterministic non-colliding numeric mail ID for a holiday."""
    return str(MAIL_ID_BASE + year * 100 + entry_index)


def _validate_period(period: object) -> str:
    if not isinstance(period, str) or _PERIOD_RE.fullmatch(period) is None:
        raise ValueError(f'Invalid rotation period: {period!r}')
    return period


def daily_receipt_key(period: str) -> str:
    """Return the rotation-scoped `issued_rewards` receipt key for `YYYY-MM`."""
    return f'rotation:{_validate_period(period)}'


def daily_mail_id_for(period: str, day: int) -> str:
    """Return the deterministic non-colliding numeric mail ID for a rotation daily login day."""
    valid_period = _validate_period(period)
    if type(day) is not int or not 1 <= day <= 28:
        raise ValueError(f'Invalid rotation login day: {day!r}')
    return str(DAILY_MAIL_ID_BASE + int(valid_period.replace('-', '')) * 100 + day)


def _load_rotation(path: Path) -> RotationCalendar:
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(doc, dict):
            raise ValueError('login_calendar.json must be a JSON object')
        raw = doc['rotation']
        if not isinstance(raw, dict):
            raise ValueError('rotation must be a JSON object')

        shared_days = _validate_day_map(raw['shared_days'], 'rotation.shared_days')
        shared_keys = set(shared_days)

        raw_monthly = raw['monthly_days']
        if not isinstance(raw_monthly, dict):
            raise ValueError('rotation.monthly_days must be a JSON object')
        if set(raw_monthly) != set(_MONTH_KEYS):
            raise ValueError('rotation.monthly_days must define exact keys 01 through 12')

        monthly_days: dict[str, dict[str, tuple[int, int, int]]] = {}
        for month_key in _MONTH_KEYS:
            month_map = _validate_day_map(raw_monthly[month_key], f'rotation.monthly_days[{month_key}]')
            month_keys = set(month_map)
            overlap = shared_keys & month_keys
            if overlap:
                raise ValueError(f'rotation.monthly_days[{month_key}] overlaps shared_days on {sorted(overlap)}')
            union = shared_keys | month_keys
            if union != _ALL_DAYS:
                missing = sorted(_ALL_DAYS - union, key=int)
                raise ValueError(f'rotation month {month_key} is missing days: {missing}')
            monthly_days[month_key] = month_map

        raw_holidays = raw['holidays']
        if not isinstance(raw_holidays, dict):
            raise ValueError('rotation.holidays must be a JSON object')
        if set(raw_holidays) != set(HOLIDAY_ORDER):
            raise ValueError(f'rotation.holidays must define exact keys {list(HOLIDAY_ORDER)}')

        holidays: list[HolidayEntry] = []
        for index, key in enumerate(HOLIDAY_ORDER, 1):
            row = raw_holidays[key]
            if not isinstance(row, dict):
                raise ValueError(f'rotation.holidays[{key}] must be a JSON object')
            title = row.get('title')
            if not isinstance(title, str) or not title:
                raise ValueError(f'rotation.holidays[{key}].title must be a non-empty string')
            message = row.get('message', '')
            if not isinstance(message, str):
                raise ValueError(f'rotation.holidays[{key}].message must be a string')
            raw_gifts = row.get('gifts')
            if not isinstance(raw_gifts, list) or not raw_gifts:
                raise ValueError(f'rotation.holidays[{key}].gifts must be a non-empty list')
            gifts = tuple(_validate_triple(item, f'rotation.holidays[{key}].gifts') for item in raw_gifts)
            raw_date = row.get('date')
            if key in FIXED_HOLIDAYS:
                fixed_date: str | None = _validate_mmdd(raw_date, f'rotation.holidays[{key}].date')
            else:
                if raw_date is not None:
                    raise ValueError(f'rotation.holidays[{key}].date must be omitted or null for movable holidays')
                fixed_date = None
            holidays.append(HolidayEntry(
                key=key,
                index=index,
                fixed_date=fixed_date,
                title=title,
                message=message,
                gifts=gifts,
            ))

        return RotationCalendar(
            shared_days=MappingProxyType(shared_days),
            monthly_days=MappingProxyType({
                month_key: MappingProxyType(month_map)
                for month_key, month_map in monthly_days.items()
            }),
            holidays=tuple(holidays),
        )
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Invalid login calendar rotation metadata: {exc}') from exc


@lru_cache(maxsize=1)
def _default_rotation() -> RotationCalendar:
    return _load_rotation(DEFAULT_CALENDAR_PATH)


def load_rotation(*, path: Path | None = None) -> RotationCalendar:
    """Return the validated immutable login rotation calendar."""
    if path is None:
        return _default_rotation()
    return _load_rotation(path)


load_rotation.cache_clear = _default_rotation.cache_clear


def month_days(month_num: int, *, rotation: RotationCalendar | None = None) -> dict[str, dict]:
    """Build the 28-day reward mapping expected by `serve_login_bonus()` for month `1..12`."""
    if type(month_num) is not int or not 1 <= month_num <= 12:
        raise ValueError(f'Invalid rotation month number: {month_num!r}')
    calendar = load_rotation() if rotation is None else rotation
    month_key = f'{month_num:02d}'
    merged = dict(calendar.shared_days)
    merged.update(calendar.monthly_days[month_key])
    return {
        str(day): {'type': kind, 'id': item_id, 'count': count}
        for day in range(1, 29)
        for kind, item_id, count in (merged[str(day)],)
    }


def read_receipts(data) -> dict[str, bool]:
    """Validate `exvius_holiday_gifts` independently of `ios_mail_rewards`."""
    if RECEIPTS_KEY not in data:
        return {}
    raw = data[RECEIPTS_KEY]
    if not isinstance(raw, dict):
        raise ValueError('Invalid iOS holiday gift receipts: must be an object.')
    for key, issued in raw.items():
        if not isinstance(key, str) or _RECEIPT_RE.fullmatch(key) is None:
            raise ValueError(
                'Invalid iOS holiday gift receipts: keys must match <YYYY>:<holiday>.')
        if type(issued) is not bool:
            raise ValueError('Invalid iOS holiday gift receipts: values must be booleans.')
    return dict(raw)


def is_enabled(data) -> bool:
    """Return whether annual holiday gift delivery is enabled for this campaign."""
    state = mail_rewards.read_state(data)
    if state is None:
        return False
    return state['settings'].get('holiday_gifts', True)


def plan(data, now=None, *, rotation: RotationCalendar | None = None) -> tuple[HolidayGrant, ...]:
    """Return due annual holiday gift mails without mutating state."""
    receipts = read_receipts(data)
    saved = read_anchor(data)
    if not is_enabled(data) or saved is None:
        return ()
    moment = mail_rewards.clock() if now is None else now
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError('Holiday gift time must include a timezone.')
    local_today = moment.astimezone(ZoneInfo(saved[1].timezone)).date()
    calendar = load_rotation() if rotation is None else rotation
    grants: list[HolidayGrant] = []
    for entry in calendar.holidays:
        if entry.fixed_date is not None:
            month, day = int(entry.fixed_date[:2]), int(entry.fixed_date[3:])
            target = date(local_today.year, month, day)
        else:
            target = holiday_date(entry.key, local_today.year)
        if target != local_today:
            continue
        receipt_key = f'{local_today.year}:{entry.key}'
        if not receipts.get(receipt_key):
            grants.append(HolidayGrant(
                key=entry.key,
                receipt_key=receipt_key,
                mail_id=mail_id_for(local_today.year, entry.index),
                title=entry.title,
                message=entry.message,
                items=entry.gifts,
            ))
    return tuple(grants)
