"""Atomic iOS ShopUseRequest command boundary; invoke under STATE_LOCK.

Covers orb-family recharges and shop 60 esper board resets handled by
``PlayerState.apply_shop_use``. Keeps ``State.player`` identity intact via
in-place publication, suppresses writes when non-live/unpersisted/unanchored
or unchanged, and returns an unchanged-state ``3oU9Ktb7`` placeholder on save
failure while reporting the failure through ``note_fn``.
"""
from __future__ import annotations

import copy
from typing import Callable

from player_state import SHOP_USE_REQUEST
from replay_calendar import read_anchor


def _unchanged_reply(spec, player):
    out = dict(spec) if isinstance(spec, dict) else {}
    out["3oU9Ktb7"] = [player._team_row()]
    return out


def apply_shop_use(
    spec,
    reply_id,
    plaintext,
    *,
    state,
    state_file,
    persist: bool,
    note_fn: Callable[[str], None],
):
    player = state.player
    if str(reply_id) != SHOP_USE_REQUEST or player is None:
        return spec
    if not persist or player.mode != "live" or read_anchor(player.data) is None:
        return _unchanged_reply(spec, player)
    candidate = copy.deepcopy(player)
    out = candidate.apply_shop_use(spec, reply_id, plaintext)
    if candidate.data == player.data:
        return _unchanged_reply(spec, player)
    if not candidate.save(str(state_file)):
        note_fn(
            f"ShopUseRequest save failed for {state_file}; "
            "previous campaign preserved and unchanged state returned"
        )
        return _unchanged_reply(spec, player)
    player.data, player.dirty = candidate.data, candidate.dirty
    return out
