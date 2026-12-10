"""Read-only exchange eligibility; commands still use the canonical payment transaction."""
from dataclasses import dataclass, field
from functools import lru_cache
import copy
import json
from pathlib import Path
from typing import Protocol

import revival_events
import revival_summons

_SCALAR_TYPES = frozenset((str, int, float, bool, type(None)))


class RewardEligibilityPolicy(Protocol):
    @property
    def anchored(self) -> bool: ...

    def rewards_allowed(self, rewards) -> bool: ...


class MerchantEligibilityPolicy(RewardEligibilityPolicy, Protocol):
    def held(self, kind, currency) -> int: ...

    def merchant_open(self, banners, currencies) -> bool: ...


class ExchangeCataloguePolicy(MerchantEligibilityPolicy, Protocol):
    def detail_open(self, offer) -> bool: ...

    def offer_allowed(self, offer) -> bool: ...

    def filter_catalogue(self, raw): ...

    def project_catalogue(self, raw, *, copy_offers: bool = True): ...

    def eligible_offer_ids(self, offers): ...

    def describe(self): ...


def _clone_flat_row(row):
    for value in row.values():
        if type(value) not in _SCALAR_TYPES:
            return copy.deepcopy(row)
    return dict(row)


def _clone_offer(offer):
    cloned = dict(offer)
    for key, value in offer.items():
        if type(value) in _SCALAR_TYPES:
            continue
        if key == 'rewards' and isinstance(value, list):
            cloned[key] = [_clone_flat_row(row) if isinstance(row, dict) else copy.deepcopy(row)
                           for row in value]
        elif key == 'event_areas' and isinstance(value, list) and all(type(item) in _SCALAR_TYPES for item in value):
            cloned[key] = list(value)
        elif isinstance(value, tuple) and all(type(item) in _SCALAR_TYPES for item in value):
            cloned[key] = value
        else:
            cloned[key] = copy.deepcopy(value)
    return cloned


class InventoryBalances:
    """Request-local inventory balance index; never cached across requests."""
    __slots__ = ('_balances',)

    def __init__(self, balances=None):
        self._balances = dict(balances) if balances else {}

    @classmethod
    def from_player_data(cls, data):
        balances = {}
        for row in data.get('inventory', {}).get('items', []):
            key = (str(row['item_type']), str(row['item_id']))
            balances[key] = balances.get(key, 0) + int(row['count'])
        return cls(balances)

    def held(self, kind, currency):
        return self._balances.get((str(kind), str(currency)), 0)


@lru_cache(maxsize=1)
def event_shops():
    return json.loads(Path(__file__).with_name('content').joinpath('event_shops.json').read_text(encoding='utf-8'))['shops']


@dataclass(frozen=True)
class MerchantPolicy:
    data: dict
    summons: revival_summons.SummonPlan
    _balances: InventoryBalances = field(init=False, repr=False, compare=False)
    _summon_ids: frozenset = field(init=False, repr=False, compare=False)
    _cutoff: str | None = field(init=False, repr=False, compare=False)
    _unit_dates: dict = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        object.__setattr__(self, '_balances', InventoryBalances.from_player_data(self.data))
        object.__setattr__(self, '_summon_ids', frozenset(self.summons.ids))
        object.__setattr__(self, '_cutoff', None if self.summons.finished else self.summons.window['to'])
        object.__setattr__(self, '_unit_dates', revival_summons.unit_dates())

    @property
    def anchored(self):
        return self.summons.anchored

    def held(self, kind, currency):
        return self._balances.held(kind, currency)

    def rewards_allowed(self, rewards):
        if self._cutoff is None:
            return True
        cutoff = self._cutoff  # Exclusive, with no summon-ticket or featured-unit exemption.
        dates = self._unit_dates
        for row in rewards:
            if int(row['kind']) == 10 and not (dates.get(str(row['id']), '') < cutoff):
                return False
        return True

    def unit_ids_allowed(self, unit_ids):
        if self._cutoff is None:
            return True
        cutoff = self._cutoff
        dates = self._unit_dates
        for uid in unit_ids:
            if not (dates.get(str(uid), '') < cutoff):
                return False
        return True

    def merchant_open(self, banners, currencies):
        if not banners:
            return True
        summon_ids = self._summon_ids
        for banner in banners:
            if str(banner) in summon_ids:
                return True
        held = self._balances.held
        for currency in currencies:
            if held(20, currency):
                return True
        return False


@dataclass(frozen=True)
class ExchangePolicy:
    data: dict
    events: revival_events.EventPlan
    _merchant: MerchantPolicy = field(init=False, repr=False, compare=False)
    _event_areas: frozenset = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        object.__setattr__(self, '_merchant', MerchantPolicy(self.data, self.events.context['summons']))
        object.__setattr__(self, '_event_areas', self.events.areas)

    @property
    def anchored(self):
        return self._merchant.anchored

    def held(self, kind, currency):
        return self._merchant.held(kind, currency)

    def rewards_allowed(self, rewards):
        return self._merchant.rewards_allowed(rewards)

    def unit_ids_allowed(self, unit_ids):
        return self._merchant.unit_ids_allowed(unit_ids)

    def detail_open(self, offer):
        if offer.get('requires_currency') and not self._merchant.held(*offer['cost']):
            return False
        areas = offer.get('event_areas')
        if areas is None:
            return True
        event_areas = self._event_areas
        for area in areas:
            if str(area) in event_areas:
                return True
        return bool(self._merchant.held(*offer['cost']))

    def offer_allowed(self, offer):
        return self.detail_open(offer) and self._merchant.rewards_allowed(offer['rewards'])

    def eligible_offer_ids(self, offers):
        return frozenset(pid for pid, offer in offers.items() if self.offer_allowed(offer))

    def merchant_open(self, banners, currencies):
        return self._merchant.merchant_open(banners, currencies)

    def project_catalogue(self, raw, *, copy_offers=True):
        details, products, offers = raw
        kept = {}
        detail_ids = set()
        areas_by_detail = {}
        for pid, offer in offers.items():
            if self.offer_allowed(offer):
                kept[pid] = _clone_offer(offer) if copy_offers else offer
                did = offer['detail']
                detail_ids.add(did)
                event_areas = offer.get('event_areas')
                if event_areas is not None:
                    area_set = areas_by_detail.get(did)
                    if area_set is None:
                        area_set = set()
                        areas_by_detail[did] = area_set
                    area_set.update(event_areas)
        shown_details = [_clone_flat_row(row) for row in details if row['3X1gLufw'] in detail_ids]
        shown_products = [_clone_flat_row(row) for row in products if row['jPV7Xc4N'] in kept]
        if areas_by_detail:
            from event_calendar import EventWindow, window
            bounds = {str(event['area']): window(event) for event in self.events.events}
            week = self.events.context['week']
            fallback = EventWindow(week.starts, week.ends).wire()
            window_by_detail = {}
            for did, areas in areas_by_detail.items():
                active = [bounds[str(area)] for area in areas if bounds.get(str(area))]
                # Without an active run: the existing leftover-currency redemption window.
                window_by_detail[did] = (
                    EventWindow(min(w.starts_at for w in active),
                                max(w.ends_at for w in active)).wire()
                    if active else fallback
                )
            for row in shown_details:
                win = window_by_detail.get(row['3X1gLufw'])
                if win is not None:
                    row.update(VjJQ51uG=win[0], m8ivD4NX=win[1])
            for row in shown_products:
                win = window_by_detail.get(row['3X1gLufw'])
                if win is not None:
                    row.update(VjJQ51uG=win[0], m8ivD4NX=win[1])
        return shown_details, shown_products, kept

    def filter_catalogue(self, raw):
        return self.project_catalogue(raw, copy_offers=True)

    def describe(self):
        return [{'id': str(850002000 + index), 'name': shop['name'], 'currency': shop['currency'],
                 'held_currency': self.held(*shop['currency'])}
                for index, shop in enumerate(event_shops())
                if self.detail_open({'event_areas': shop['event_areas'], 'cost': shop['currency']})]


def merchant_policy(data, now=None, *, summons=None):
    return MerchantPolicy(data, summons if summons is not None else revival_summons.plan(data, now))


def policy(data, now=None, *, events=None):
    return ExchangePolicy(data, events if events is not None else revival_events.plan(data, now))
