"""Native chest master rows and durable settlement of reported treasure IDs."""
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
from typing import Callable

from ffbe_state import State, _note
from player_state import switch_position

GROUP = 'pDFgB3i0'
RESULT = '09HRWXDf'
# MissionResultResponse::readParam in the pinned GL9 libgame.so. These are
# category-5 treasure channels, each containing kind:id:count triples.
CHEST_CHANNELS = {20: 'Z7G0yxXe', 21: 'Mh1BA4uv', 22: '30u6XYiB', 23: '95JxZzuG'}


def _rows(request, group):
    rows = request.get(group)
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


@dataclass(frozen=True)
class TreasureIntent:
    """Decoded treasure-settlement rows extracted from one request body."""

    towns: tuple[dict, ...]
    nodes: tuple[dict, ...]
    results: tuple[dict, ...]

    def pending(self, out: dict) -> bool:
        """Return whether ``out`` and this request carry stageable treasure input."""
        return bool(self.towns) or bool(self.nodes and self.results and RESULT in out)


def read_intent(request: dict) -> TreasureIntent:
    """Extract stageable town and mission treasure rows from a decoded request."""
    return TreasureIntent(
        towns=tuple(_rows(request, 'JcxS6A8N')),
        nodes=tuple(_rows(request, 'jQsE54Iz')),
        results=tuple(_rows(request, RESULT)),
    )


def _credit(iid, row):
    player = State.player
    credited = player.data.get('exvius_field_treasures', [])
    if iid in credited:
        return False
    # Preserved prototype and retail rows can name the same global chest.
    # Mission results report reward/switch tuples, so those aliases must not
    # turn one reported chest into multiple inventory grants.
    if row['switch'] and any(
            old.get('switch') == row['switch'] and old.get('rewards') == row['rewards']
            for key in credited for old in [catalogue().get(str(key), {})]):
        return False
    rewards = [{'kind': int(k), 'id': int(i), 'count': int(n)}
               for k, i, n in (entry.split(':') for entry in row['rewards'].split(','))]
    if not all(player._can_credit(reward) for reward in rewards):
        _note('field treasure: unprojectable reward for ' + iid)
        return False
    if player._grant_items(rewards) != rewards:
        raise RuntimeError('partial field treasure grant')
    player.data.setdefault('exvius_field_treasures', []).append(iid)
    pos = switch_position(row['switch'])
    if pos:
        player.grant_switch(*pos)
    player.dirty = True
    print('field treasure: credited ' + iid + ' ' + row['rewards'], flush=True)
    return True


def _mission_treasures(out, intent):
    nodes = intent.nodes
    results = intent.results
    if not nodes or not results or RESULT not in out:
        return out
    attempt = State.player.data.get('exvius_repeat', {}).get('attempt', {})
    mid = str(nodes[0].get('qo3PECw6') or '')
    # This transform follows normal reward credit and completion in the pipeline.
    # Walking out of an exploration settles treasures with cleared=False too.
    # The matching loaded result, exact reward and opening switch are required.
    if (attempt.get('mid') != mid or attempt.get('status') != 'completed'
            or not attempt.get('normal_rewards_recorded')):
        return out
    # GL9 MissionResultInfoBase::toJsonGroup writes each kind's opened-chest
    # tuples in its own channel: items Z7G0yxXe, equipment Mh1BA4uv, materia
    # 30u6XYiB. R1kg3EBA is retained for the earlier request form used by saved clients.
    reported = {entry for channel in (*CHEST_CHANNELS.values(), 'R1kg3EBA')
                for entry in str(results[0].get(channel) or '').split(',') if entry}
    opened = set(str(nodes[0].get('dIPkNn61') or '').split(','))
    display = {}
    for iid, row in catalogue().items():
        missions = set(map(str, row.get('missions', [])))
        if row.get('mission'):
            missions = {str(row['mission'])}
        if missions and mid not in missions:
            continue
        if not missions and (row.get('town') or row.get('towns')):
            continue
        if row['switch'] and str(row['switch']) not in opened:
            continue
        entries = row['rewards'].split(',')
        if not all(entry + ':' + str(row['switch']) in reported for entry in entries):
            continue
        if any(int(entry.split(':')[0]) not in (*CHEST_CHANNELS, 30, 50, 51, 60) for entry in entries):
            continue
        if _credit(iid, row):
            attempt.setdefault('field_treasures', []).append(iid)
        # A retry can repeat its result display but cannot pay a second time.
        if iid not in attempt.get('field_treasures', []):
            continue
        for entry in entries:
            kind, item, count = map(int, entry.split(':'))
            if kind in (30, 50, 51):
                continue  # authoritative currency totals come from PlayerState
            channel = 'eAM5B1qt' if kind == 60 else CHEST_CHANNELS[kind]
            # In THIS group eAM5B1qt is recipe ID CSV, not the ownership bitmap.
            display.setdefault(channel, []).append(str(item) if kind == 60 else entry)
    if display:
        out = deepcopy(out)
        for result in out[RESULT]:
            if isinstance(result, dict):
                for channel, entries in display.items():
                    result[channel] = ','.join(entries)
    return out


@lru_cache(maxsize=1)
def _raw_catalogue():
    path = Path(__file__).with_name('content') / 'field_treasures.json'
    rows = json.loads(path.read_text(encoding='utf8'))['treasures']
    return {str(row['id']): row for row in rows}


@lru_cache(maxsize=1)
def _projectable_catalogue():
    player = State.player
    if player is None:
        return _raw_catalogue()
    kept = {}
    quarantined = []
    for iid, row in _raw_catalogue().items():
        rewards = []
        for entry in str(row.get('rewards') or '').split(','):
            fields = entry.split(':')
            if len(fields) != 3 or not all(field.isdigit() for field in fields):
                rewards.append(None)
                continue
            rewards.append(dict(zip(('kind', 'id', 'count'), map(int, fields))))
        if rewards and all(reward is not None and player._can_credit(reward)
                           for reward in rewards):
            kept[iid] = row
        else:
            quarantined.append(iid)
    if quarantined:
        _note('field treasure: quarantined unprojectable rows ' + ','.join(quarantined))
    return kept


def catalogue():
    """Only chests whose complete reward can be represented by the client.

    The raw master contains three malformed reward references. Serving those
    rows leaves a visible chest that can never settle, so they stay preserved
    in the source file but are quarantined from the runtime catalogue.
    """
    return _projectable_catalogue() if State.player is not None else _raw_catalogue()


def serve(
    spec,
    plaintext,
    reply_id=None,
    *,
    snapshot: Callable[[dict], dict] = deepcopy,
):
    """The GL9 script otherwise skips rewards when FieldTreasureMst is absent."""
    if not isinstance(spec, dict) or State.player is None:
        return spec
    out = dict(spec)
    if reply_id is None or reply_id in {'75fYdNxq', 'X07iYtp5', '6H1R9WID', 'jnw49dUq'}:
        out[GROUP] = [{'4tNM5fGC': iid, '1IdhQ3Rw': '1', 'NiG2wL3A': row['rewards'],
                       'juA0Z4m7': str(row['switch']), 'dIPkNn61': str(row['switch'])}
                      for iid, row in catalogue().items()]
    try:
        req = json.JSONDecoder().raw_decode(plaintext)[0] if plaintext else {}
    except (ValueError, TypeError):
        return out
    if not isinstance(req, dict) or State.player.mode == 'frozen':
        return out
    intent = read_intent(req)
    if not intent.pending(out):
        return out
    # GL9 TownUpdateRequest::createBody: NiG2wL3A is TreasureGetInfoList::toCsv.
    before, dirty_before = snapshot(State.player.data), State.player.dirty
    try:
        return _settle(out, intent)
    except Exception:
        State.player.data, State.player.dirty = before, dirty_before
        raise


def _settle(out, intent):
    for node in intent.towns:
        from exvius_actions import _mst
        town = str(node.get('Gh92V3Tx') or '')
        if town in _mst('F_TOWN_MST.ndjson', 'Gh92V3Tx'):
            State.player.data.setdefault('progress', {}).setdefault('visited_towns', {})[town] = True
            State.player.dirty = True
            if State.player.restore_story_clear_rewards():
                out.update(State.player.groups())
        for iid in str(node.get('NiG2wL3A') or '').split(','):
            row = catalogue().get(iid)
            if row is None:
                if iid:
                    _note('field treasure: missing reward definition for ' + iid)
                continue
            towns = set(map(str, row.get('towns', [])))
            if row.get('town'):
                towns = {str(row['town'])}
            if not towns and (row.get('mission') or row.get('missions')):
                continue
            if towns and str(node.get('Gh92V3Tx')) not in towns:
                _note('field treasure: town mismatch for ' + iid)
                continue
            if not towns:
                from exvius_actions import _mst
                if str(node.get('Gh92V3Tx')) not in _mst('F_TOWN_MST.ndjson', 'Gh92V3Tx'):
                    continue
            _credit(iid, row)
    return _mission_treasures(out, intent)
