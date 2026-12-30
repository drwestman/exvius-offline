"""Explicit iOS inbox commands; invoke under the canonical engine's STATE_LOCK."""
import copy
from datetime import timezone
from typing import Protocol

from engine_profile import current_profile
from replay_calendar import read_anchor
import revival_adventurer_story as adventurer_story
import revival_free_event_units as free_units
import revival_login_rotation as login_rotation
import revival_mail_rewards as policy

SYNC_REPLIES = frozenset({'75fYdNxq', 'Daud71Hn'})  # Initialize and RoutineHomeUpdate.
STORY_SYNC_REPLIES = frozenset({'x5Unqg2d'})  # MissionEndRequest.


class MailChannel(Protocol):
    """Narrow protocol for an explicit, atomically staged iOS mail channel."""

    def plan(self, data, now) -> tuple: ...

    def stage(self, candidate, grants: tuple, occupied: set[str], now) -> None: ...


class RewardMailChannel:
    """Weekly summon gift and historical replay reward mail channel."""

    def plan(self, data, now) -> tuple:
        return policy.plan(data, now)

    def stage(self, candidate, grants: tuple, occupied: set[str], now) -> None:
        if not grants:
            return
        ledger = candidate.data[policy.STATE_KEY]
        from player_state import _mail_item_string
        send_date = now.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        for grant in grants:
            rows = [dict(zip(('kind', 'id', 'count'), item)) for item in grant.items]
            if not rows or any(not candidate._can_credit(row) or not _mail_item_string([
                    {'item_type': row['kind'], 'item_id': row['id'], 'count': row['count']}]) for row in rows):
                raise ValueError(f'The iOS gift {grant.key} has unsupported attachments; delivery was not recorded.')
            mid = ledger['next_id']
            while str(mid) in occupied:
                mid -= 1
            if mid <= policy.ID_BOTTOM:
                raise ValueError('The iOS reward inbox ID range is exhausted.')
            delivered = candidate.deliver_mail(
                grant.title, grant.items, mail_id=str(mid), message=grant.message,
                icon_type=2, attach_type=1, send_date=send_date)
            if delivered is None:
                raise ValueError(f'The iOS gift {grant.key} could not be delivered.')
            delivered['ios_reward_key'] = grant.key
            ledger['issued'][grant.key] = str(mid)
            ledger['next_id'] = mid - 1
            if grant.key.startswith('weekly:'):
                ledger['weekly_last'] = int(grant.key.split(':')[1])
            occupied.add(str(mid))


class FreeEventUnitChannel:
    """Verified free event unit mail channel with durable per-root receipts."""

    def __init__(self, *, catalogue_loader=free_units.catalogue, unit_lookup=None, item_serializer=None):
        self._catalogue_loader = catalogue_loader
        self._unit_lookup = unit_lookup
        self._item_serializer = item_serializer

    def plan(self, data, now) -> tuple:
        receipts = free_units.read_receipts(data)
        if not free_units.is_enabled(data) or read_anchor(data) is None:
            return ()
        return tuple(entry for entry in self._catalogue_loader() if not receipts.get(entry.root))

    def stage(self, candidate, grants: tuple, occupied: set[str], now) -> None:
        if not grants:
            return
        if self._unit_lookup is None or self._item_serializer is None:
            from player_state import unit_mst, _mail_item_string
            unit_lookup = unit_mst if self._unit_lookup is None else self._unit_lookup
            item_serializer = _mail_item_string if self._item_serializer is None else self._item_serializer
        else:
            unit_lookup = self._unit_lookup
            item_serializer = self._item_serializer
        for entry in self._catalogue_loader():
            master = unit_lookup(entry.unit)
            if not master or str(master.get('I3SKJ4q0')) == '1' or str(master.get('woghJa61')) != entry.root:
                raise ValueError(f'Invalid free event unit definition for {entry.unit}.')
            reward = {'kind': 10, 'id': int(entry.unit), 'count': 1}
            if not candidate._can_credit(reward) or not item_serializer([
                    {'item_type': 10, 'item_id': int(entry.unit), 'count': 1}]):
                raise ValueError(
                    f'The iOS free event unit {entry.unit} has unsupported attachments; delivery was not recorded.')
        send_date = now.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        receipts = candidate.data.setdefault(free_units.RECEIPTS_KEY, {})
        for entry in grants:
            if entry.mail_id in occupied:
                raise ValueError(
                    f'The iOS free event unit mail ID {entry.mail_id} collides with an existing inbox entry.')
            delivered = candidate.deliver_mail(
                free_units.TITLE_PREFIX + entry.name,
                [(10, int(entry.unit), 1)],
                mail_id=entry.mail_id,
                message=free_units.MESSAGE,
                icon_type=free_units.ICON_TYPE,
                attach_type=free_units.ATTACH_TYPE,
                send_date=send_date,
            )
            if delivered is None:
                raise ValueError(f'The iOS free event unit {entry.unit} could not be delivered.')
            receipts[entry.root] = True
            occupied.add(entry.mail_id)
            candidate.dirty = True


class AdventurerStoryChannel:
    """Cleared Adventurer Story awakening-material milestone mail channel."""

    def __init__(self, *, catalogue_loader=adventurer_story.catalogue, item_serializer=None):
        self._catalogue_loader = catalogue_loader
        self._item_serializer = item_serializer

    def plan(self, data, now) -> tuple:
        if self._catalogue_loader is adventurer_story.catalogue:
            return adventurer_story.plan(data)
        adventurer_story.read_receipts(data)
        if not adventurer_story.is_enabled(data) or read_anchor(data) is None:
            return ()
        progress = data.get('progress')
        raw_cleared = progress.get('cleared_missions') if isinstance(progress, dict) else None
        if not raw_cleared:
            return ()
        return adventurer_story.plan(data, entries=self._catalogue_loader())

    def stage(self, candidate, grants: tuple, occupied: set[str], now) -> None:
        if not grants:
            return
        if self._item_serializer is None:
            from player_state import _mail_item_string
            item_serializer = _mail_item_string
        else:
            item_serializer = self._item_serializer
        for entry in grants:
            rows = [dict(zip(('kind', 'id', 'count'), item)) for item in entry.materials]
            if not rows or any(
                not candidate._can_credit(row)
                or not item_serializer([{'item_type': row['kind'], 'item_id': row['id'], 'count': row['count']}])
                for row in rows
            ):
                raise ValueError(
                    f'The iOS Adventurer Story milestone {entry.mission} has unsupported attachments; delivery was not recorded.')
        send_date = now.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        receipts = candidate.data.setdefault(adventurer_story.RECEIPTS_KEY, {})
        for entry in grants:
            if entry.mail_id in occupied:
                raise ValueError(
                    f'The iOS Adventurer Story mail ID {entry.mail_id} collides with an existing inbox entry.')
            delivered = candidate.deliver_mail(
                adventurer_story.TITLE_PREFIX + entry.quest,
                entry.materials,
                mail_id=entry.mail_id,
                message=f'Season {entry.season_id} ({entry.season_name}) story milestone awakening materials.',
                icon_type=adventurer_story.ICON_TYPE,
                attach_type=adventurer_story.ATTACH_TYPE,
                send_date=send_date,
            )
            if delivered is None:
                raise ValueError(f'The iOS Adventurer Story milestone {entry.mission} could not be delivered.')
            receipts[entry.mission] = True
            occupied.add(entry.mail_id)
            candidate.dirty = True


class HolidayMailChannel:
    """Annual fixed and movable holiday gift mail channel."""

    def __init__(self, *, rotation_loader=login_rotation.load_rotation, item_serializer=None):
        self._rotation_loader = rotation_loader
        self._item_serializer = item_serializer

    def plan(self, data, now) -> tuple:
        if self._rotation_loader is login_rotation.load_rotation:
            return login_rotation.plan(data, now)
        login_rotation.read_receipts(data)
        if not login_rotation.is_enabled(data) or read_anchor(data) is None:
            return ()
        return login_rotation.plan(data, now, rotation=self._rotation_loader())

    def stage(self, candidate, grants: tuple, occupied: set[str], now) -> None:
        if not grants:
            return
        if self._item_serializer is None:
            from player_state import _mail_item_string
            item_serializer = _mail_item_string
        else:
            item_serializer = self._item_serializer
        for grant in grants:
            rows = [dict(zip(('kind', 'id', 'count'), item)) for item in grant.items]
            if not rows or any(
                not candidate._can_credit(row)
                or not item_serializer([{'item_type': row['kind'], 'item_id': row['id'], 'count': row['count']}])
                for row in rows
            ):
                raise ValueError(
                    f'The iOS holiday gift {grant.receipt_key} has unsupported attachments; delivery was not recorded.')
        send_date = now.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        receipts = candidate.data.setdefault(login_rotation.RECEIPTS_KEY, {})
        for grant in grants:
            if grant.mail_id in occupied:
                raise ValueError(
                    f'The iOS holiday gift mail ID {grant.mail_id} collides with an existing inbox entry.')
            delivered = candidate.deliver_mail(
                grant.title,
                grant.items,
                mail_id=grant.mail_id,
                message=grant.message,
                icon_type=login_rotation.ICON_TYPE,
                attach_type=login_rotation.ATTACH_TYPE,
                send_date=send_date,
            )
            if delivered is None:
                raise ValueError(f'The iOS holiday gift {grant.receipt_key} could not be delivered.')
            receipts[grant.receipt_key] = True
            occupied.add(grant.mail_id)
            candidate.dirty = True


DEFAULT_CHANNELS: tuple[MailChannel, ...] = (
    RewardMailChannel(),
    FreeEventUnitChannel(),
    AdventurerStoryChannel(),
    HolidayMailChannel(),
)


def synchronize(state, state_file, *, now=None, channels=None):
    player = state.player
    if player is None or player.mode != 'live':
        return False
    now = now if now is not None else policy.clock()
    active_channels = DEFAULT_CHANNELS if channels is None else channels
    planned = [(channel, channel.plan(player.data, now)) for channel in active_channels]
    if not any(grants for _channel, grants in planned):
        return False
    candidate = copy.deepcopy(player)
    issued = candidate.data.get(policy.STATE_KEY, {}).get('issued', {})
    occupied = {str(row['mail_id']) for row in candidate.mailbox} | set(issued.values())
    for channel, grants in planned:
        if grants:
            channel.stage(candidate, grants, occupied, now)
    if not candidate.save(str(state_file)):
        raise OSError('The iOS reward delivery could not be saved; the previous inbox is preserved.')
    player.data, player.dirty = candidate.data, candidate.dirty
    return True


def synchronize_for_reply(spec, reply_id, state, state_file, *, persist=True):
    if current_profile().replay is not None and reply_id in SYNC_REPLIES:
        if not persist:
            raise ValueError('iOS reward delivery requires state persistence.')
        synchronize(state, state_file)
    return spec


def synchronize_story_for_reply(spec, reply_id, state, state_file, *, mid=None, persist=True, now=None):
    if current_profile().replay is None or reply_id not in STORY_SYNC_REPLIES:
        return spec
    if not isinstance(spec, dict) or not mid or '09HRWXDf' not in spec:
        return spec
    player = state.player
    if player is None or player.mode != 'live':
        return spec
    channel = AdventurerStoryChannel()
    moment = now if now is not None else policy.clock()
    grants = channel.plan(player.data, moment)
    if not grants:
        return spec
    from revival_battle_commands import in_transaction
    if in_transaction():
        issued = player.data.get(policy.STATE_KEY, {}).get('issued', {})
        occupied = {str(row['mail_id']) for row in player.mailbox} | set(issued.values())
        channel.stage(player, grants, occupied, moment)
        return spec
    if not persist:
        raise ValueError('iOS reward delivery requires state persistence.')
    synchronize(state, state_file, now=moment, channels=(channel,))
    return spec


def receipt(spec, plaintext):
    from ffbe_state import State, STATE_FILE, STATE_PERSIST
    from ffbe_player import _serve_mail
    player = State.player
    policy.read_state(player.data)
    free_units.read_receipts(player.data)
    adventurer_story.read_receipts(player.data)
    login_rotation.read_receipts(player.data)
    if player.mode == 'frozen':
        return _serve_mail(spec, 'XK7efER9', plaintext)
    if player.mode != 'live':
        return spec
    if not STATE_PERSIST:
        raise ValueError('iOS mail receipts require state persistence.')
    candidate = copy.deepcopy(player)
    State.player = candidate
    try:
        out = _serve_mail(spec, 'XK7efER9', plaintext)
    finally:
        State.player = player
    if candidate.data != player.data:
        if not candidate.save(STATE_FILE):
            raise OSError('The iOS mail receipt could not be saved; the previous inbox and inventory are preserved.')
        player.data, player.dirty = candidate.data, candidate.dirty
    return out
