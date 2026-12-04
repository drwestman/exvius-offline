"""Friend-gift domain rules, preferences, wire projection, and daily sync."""
from __future__ import annotations

from copy import deepcopy
from datetime import timezone
from functools import lru_cache
import json
from pathlib import Path
import random
import time

from ffbe_state import State
from player_state import STORAGE_CURRENCY, _load_ndjson


@lru_cache(maxsize=1)
def gift_masters() -> dict[str, dict]:
    """Load the gift master table from content/gifts.json keyed by Utx8P1Qo."""
    path = Path(__file__).with_name("content") / "gifts.json"
    rows = json.loads(path.read_text(encoding="utf8"))["rows"]
    return {str(row["Utx8P1Qo"]): row for row in rows}


def gift_ids() -> tuple[str, ...]:
    """Return all valid gift master IDs from content/gifts.json."""
    return tuple(gift_masters())


def default_gift_id() -> str:
    """Return INITIAL_GIFT_ID from F_DEFINE_MST, falling back to native '10'."""
    try:
        row = _load_ndjson("F_DEFINE_MST.ndjson", "AK8Nn7ta").get("INITIAL_GIFT_ID")
    except FileNotFoundError:
        row = None
    if row and row.get("YjIUDJ97") is not None:
        return str(row["YjIUDJ97"])
    return "10"


def resolve_preferred_gift(raw_gift, *, fallback=None, require_fn=None) -> str | None:
    """Validate a preferred gift ID against gift_masters(); return canonical str ID or None."""
    masters = gift_masters()
    if isinstance(raw_gift, (int, str)) and not isinstance(raw_gift, bool):
        candidate = str(raw_gift)
        if candidate in masters:
            return candidate
    if require_fn is not None:
        if raw_gift in (None, "", 0) and not isinstance(raw_gift, bool) and fallback is not None:
            fb = str(fallback)
            if fb in masters:
                return fb
        require_fn(False, "unknown preferred gift")
    return None


def set_preferred_gift(player, raw_gift, *, fallback=None, require_fn=None) -> str | None:
    """Validate and persist a preferred gift ID on a live player; return canonical str ID or None."""
    if player is None or player.mode == "frozen":
        return None
    selected = resolve_preferred_gift(raw_gift, fallback=fallback, require_fn=require_fn)
    if selected is None:
        return None
    gift_id = int(selected)
    profile = player.data.setdefault("profile", {})
    if profile.get("gift_id") != gift_id:
        profile["gift_id"] = gift_id
        player.dirty = True
    return selected


def friend_gift_id(friend_id, override=None) -> str:
    """Deterministically select a valid gift master ID, honoring an explicit override."""
    ids = gift_ids()
    if override is not None:
        text = str(override).strip()
        if text not in ids:
            raise ValueError(f"invalid gift_id {override!r}")
        return text
    return random.Random(f"exvius-friend-gift-{friend_id}").choice(ids)


def gift_day(data=None, now=None) -> str:
    """Return the active gift reset day (campaign local in iOS replay, UTC in legacy)."""
    from engine_profile import current_profile
    if current_profile().replay is not None:
        from revival_daily import day as daily_day
        target = State.player.data if data is None else data
        return daily_day(target, now=now)[0]
    if now is not None:
        return now.astimezone(timezone.utc).strftime("%Y-%m-%d")
    return time.strftime("%Y-%m-%d", time.gmtime())


def gift_now_epoch(now=None) -> int:
    """Return epoch seconds consistent with the active gift clock."""
    if now is not None:
        return int(now.timestamp())
    from engine_profile import current_profile
    if current_profile().replay is not None:
        from revival_daily import clock as daily_clock
        return int(daily_clock().timestamp())
    return int(time.time())


def _is_outgoing_gift(row: dict, uid: str) -> bool:
    return bool(uid) and str(row.get("m94IYp6a") or "") == uid


def _is_visible_gift_row(row: dict, uid: str, sent: dict, today: str) -> bool:
    if _is_outgoing_gift(row, uid):
        return sent.get(str(row.get("bUfq8BJ3") or "")) == today
    return str(row.get("Igd28KXq", "0")) == "0"


def visible_gift_rows(data: dict, state: dict | None = None, today: str | None = None) -> list[dict]:
    """Project only current-day outgoing sends and unreceived incoming gifts for h5XGny0N."""
    gift_state = data.get("exvius_gift", {}) if state is None else state
    receipts = gift_state.get("receipts", {})
    if not receipts:
        return []
    identity = data.get("identity", {})
    uid = str(identity.get("friend_id") or identity.get("user_id") or "")
    sent = gift_state.get("sent", {})
    day = today if today is not None else gift_day(data)
    return [deepcopy(row) for row in receipts.values()
            if _is_visible_gift_row(row, uid, sent, day)]


def _cap_claimed_ledger(claimed: dict) -> None:
    while len(claimed) > 1000:
        claimed.pop(next(iter(claimed)))


def prune_gift_state(state: dict, uid: str, today: str) -> None:
    """Drop prior-day outgoing rows and claimed incoming receipts while keeping a claimed-ID ledger."""
    receipts = state.get("receipts")
    sent = state.get("sent")
    if isinstance(receipts, dict):
        sent_map = sent if isinstance(sent, dict) else {}
        stale_keys = []
        claimed_keys = []
        for key, row in receipts.items():
            if not isinstance(row, dict):
                stale_keys.append(key)
            elif _is_outgoing_gift(row, uid):
                if sent_map.get(str(row.get("bUfq8BJ3") or "")) != today:
                    stale_keys.append(key)
            elif str(row.get("Igd28KXq", "0")) != "0":
                claimed_keys.append(key)
        for key in stale_keys:
            receipts.pop(key, None)
        if claimed_keys:
            claimed = state.setdefault("claimed", {})
            for key in claimed_keys:
                claimed[key] = uid
                receipts.pop(key, None)
            _cap_claimed_ledger(claimed)
    for field in ("sent", "received_from"):
        days = state.get(field)
        if isinstance(days, dict):
            for fid in [k for k, day in days.items() if day != today]:
                days.pop(fid, None)


def _next_receipt_id(gifts: dict, claimed: dict, stamp: str) -> int:
    return max([int(key) for key in gifts if str(key).isdigit()] +
               [int(key) for key in claimed if str(key).isdigit()] +
               [int(stamp)]) + 1


def gift_receipt(key: str, sender: str, recipient: str, name: str, rank, unit: dict,
                 gift_id: str, stamp: str, *, emblem_id=0) -> dict:
    """Build a UserGiftInfo wire dictionary for h5XGny0N."""
    row = gift_masters()[gift_id]
    kind, target, count = (int(row[k]) for k in ("YWF08vZS", "6uIYE15X", "Qy5EvcK1"))
    # Native currency rewards are type:amount, ordinary items
    # are type:id:amount (GameUtils::convertToRewardItemInfo).
    reward = f"{kind}:{count}" if kind in STORAGE_CURRENCY else f"{kind}:{target}:{count}"
    return {"2HqjK1F7": key, "f5LHNT4v": stamp, "m94IYp6a": str(sender),
            "9WsTg26F": str(unit["master_id"]), "AJGfV35v": name,
            "QSf4NDq3": str(rank), "wjX34YxG": str(unit["level"]),
            "bUfq8BJ3": str(recipient), "Igd28KXq": "0",
            "jsvoa0I2": reward,
            "n69quiCJ": str(emblem_id or 0), "vs48LZrt": "0"}


def needs_daily_friend_gifts(data: dict, *, today: str | None = None) -> bool:
    """Return True when proactive daily friend gifts have not synced for today."""
    day = today if today is not None else gift_day(data)
    last_sync = str(data.get("exvius_gift", {}).get("daily_sync") or "")
    return last_sync < day


def sync_daily_friend_gifts(player=None, *, today: str | None = None, now=None) -> bool:
    """Issue once-per-day proactive incoming gifts for accepted friends on live players."""
    player = State.player if player is None else player
    if player is None or player.mode != "live":
        return False
    day = today if today is not None else gift_day(player.data, now=now)
    before_state = player.data.get("exvius_gift", {})
    if str(before_state.get("daily_sync") or "") >= day:
        return False
    from ffbe_friends import all_friends
    friends = all_friends(player.data)
    state = deepcopy(before_state)
    uid = player.friend_id()
    prune_gift_state(state, uid, day)
    if not friends and state == before_state:
        return False
    gifts = state.setdefault("receipts", {})
    received_from = state.setdefault("received_from", {})
    claimed = state.get("claimed", {})
    stamp = str(gift_now_epoch(now=now))
    masters = gift_masters()
    fallback = default_gift_id()
    preferred = str(player.data.get("profile", {}).get("gift_id") or fallback)
    if preferred not in masters:
        preferred = fallback
    next_id = _next_receipt_id(gifts, claimed, stamp)
    for friend in friends:
        fid = str(friend["friend_id"])
        if fid == uid or received_from.get(fid) == day:
            continue
        incoming = str(next_id)
        next_id += 1
        gifts[incoming] = gift_receipt(
            incoming, fid, uid, friend["display_name"],
            friend["rank"], friend["unit"], preferred, stamp,
            emblem_id=friend.get("emblem_id", 0))
        received_from[fid] = day
    state["daily_sync"] = day
    player.data["exvius_gift"] = state
    player.dirty = True
    return True


def record_gift_sends(state: dict, player, entries_raw: str, selected: str,
                      today: str, stamp: str, require_fn) -> int:
    """Validate and record daily gift sends plus deduplicated reciprocation."""
    from ffbe_friends import all_friends
    friends = {str(f["friend_id"]): f for f in all_friends(player.data)}
    masters = gift_masters()
    gifts = state.setdefault("receipts", {})
    sent = state.setdefault("sent", {})
    received_from = state.setdefault("received_from", {})
    next_id = _next_receipt_id(gifts, state.get("claimed", {}), stamp)
    uid = player.friend_id()
    leader = player.data["roster"][0]
    handle = str(player.data["identity"].get("handle_name") or "Rain")
    rank = player.data["rank"]["level"]
    seen = set()
    sent_count = 0
    for entry in str(entries_raw).split(","):
        parts = entry.split(":")
        require_fn(len(parts) == 2 and parts[0] in friends, "gift recipient is not an offline friend")
        friend_id, gift_id = parts
        require_fn(friend_id not in seen and gift_id in masters, "duplicate recipient or unknown gift")
        seen.add(friend_id)
        if sent.get(friend_id) == today:
            continue
        friend = friends[friend_id]
        for old_key in [k for k, r in gifts.items()
                        if _is_outgoing_gift(r, uid) and str(r.get("bUfq8BJ3") or "") == friend_id]:
            gifts.pop(old_key, None)
        outgoing = str(next_id)
        next_id += 1
        gifts[outgoing] = gift_receipt(outgoing, uid, friend_id, handle, rank, leader, gift_id, stamp)
        if received_from.get(friend_id) != today:
            incoming = str(next_id)
            next_id += 1
            gifts[incoming] = gift_receipt(
                incoming, friend_id, uid, friend["display_name"],
                friend["rank"], friend["unit"], selected, stamp,
                emblem_id=friend.get("emblem_id", 0))
            received_from[friend_id] = today
        sent[friend_id] = today
        sent_count += 1
    return sent_count


def collect_gift_claims(state: dict, uid: str, ids: list[str], triples_fn, require_fn) -> tuple[list[dict], list[str]]:
    """Validate requested incoming receipt IDs and return parsed rewards and claimed IDs."""
    gifts = state.get("receipts", {})
    claimed_view = state.get("claimed", {})
    rewards, pending_ids = [], []
    for iid in ids:
        gift = gifts.get(iid)
        if gift is None:
            require_fn(claimed_view.get(iid) == uid, "gift receipt does not belong to player")
            continue
        require_fn(str(gift.get("bUfq8BJ3")) == uid, "gift receipt does not belong to player")
        if str(gift.get("Igd28KXq", "0")) == "0":
            reward = str(gift.get("jsvoa0I2") or "")
            parts = reward.split(":")
            if len(parts) == 2 and parts[0].isdigit() and int(parts[0]) in STORAGE_CURRENCY:
                reward = parts[0] + ":0:" + parts[1]
            rewards.extend(triples_fn(reward))
            pending_ids.append(iid)
    return rewards, pending_ids


def finalize_gift_claims(state: dict, uid: str, pending_ids: list[str]) -> None:
    """Remove claimed incoming receipts and record them in the bounded claimed-ID ledger."""
    if not pending_ids:
        return
    gifts = state.setdefault("receipts", {})
    claimed = state.setdefault("claimed", {})
    for iid in pending_ids:
        gifts.pop(iid, None)
        claimed[iid] = uid
    _cap_claimed_ledger(claimed)
