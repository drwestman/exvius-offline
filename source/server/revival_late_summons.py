"""iOS-only additive late JP summon definitions and unit release dates.

Keeps legacy gacha_named.json, gacha_authored.json, and checksum-pinned
content/upstream/* unchanged while exposing the 63 v0.1.92 9400xxx banners
and the 112 active non-_list_only r40-r57 banners from source/server/summon/full/.
"""
import hashlib
import json
from pathlib import Path
from types import MappingProxyType

PRIOR_LATE_JP_BANNER_IDS = (
    '9400177', '9400178', '9400180', '9400181', '9400182', '9400183', '9400184',
    '9400185', '9400186', '9400187', '9400188', '9400189', '9400190', '9400191',
    '9400192', '9400193', '9400194', '9400195', '9400196', '9400197', '9400198',
    '9400199', '9400200', '9400201', '9400202', '9400203', '9400204', '9400205',
    '9400206', '9400207', '9400208', '9400209', '9400210', '9400211', '9400212',
    '9400213', '9400214', '9400215', '9400216', '9400217', '9400218', '9400219',
    '9400220', '9400221', '9400222', '9400223', '9400225', '9400226', '9400227',
    '9400228', '9400229', '9400230', '9400231', '9400232', '9400233', '9400234',
    '9400235', '9400236', '9400244', '9400245', '9400246', '9400247', '9400248',
)

R57_ACTIVE_BANNER_IDS = (
    '9100376', '9100377', '9100378', '9400224', '9400237', '9400264', '9400265',
    '9400266', '9400267', '9400268', '9400269', '9400270', '9400271', '9400272',
    '9400273', '9400274', '9400600', '9400601', '9400602', '9400603', '9400604',
    '9400605', '9400606', '9400607', '9400608', '9400609', '9400610', '9400611',
    '9400612', '9400613', '9400614', '9400615', '9400616', '9400617', '9400618',
    '9400619', '9400620', '9400621', '9400622', '9400623', '9400624', '9400625',
    '9400626', '9400627', '9400628', '9400629', '9400630', '9400631', '9400632',
    '9400633', '9400634', '9400635', '9400636', '9400637', '9400640', '9400641',
    '9400642', '9400643', '9400644', '9400645', '9400646', '9400647', '9400648',
    '9400649', '9400650', '9400651', '9400652', '9400653', '9400654', '9400655',
    '9400656', '9400657', '9400658', '9400659', '9400660', '9400661', '9400662',
    '9400664', '9400665', '9400760', '9400761', '9400762', '9400763', '9400764',
    '9400773', '9400774', '9400775', '9400900', '9656004', '9656005', '9656006',
    '9656007', '9656008', '9656009', '9656010', '9656011', '9656012', '9656013',
    '9656014', '9656015', '9656016', '9656017', '9656018', '9656019', '9656020',
    '9656021', '9656022', '9656023', '9656024', '9656025', '9656026', '9656027',
)

LATE_JP_BANNER_IDS = PRIOR_LATE_JP_BANNER_IDS + R57_ACTIVE_BANNER_IDS

# Authored Box Summons in gacha_authored.json with `art: null` whose English
# banner artwork lives in source/server/summon/full/<id>.json.
AUTHORED_ART_HYDRATION_IDS = ('9655001', '9656001')

# Release dates for the 80 non-material units in the 175 additive banners that
# lack entries in unit_release.json / unit_release_global.json, preventing pool,
# exchange, and simulated-friend leaks into earlier historical replay windows.
LATE_JP_UNIT_DATES = MappingProxyType({
    '100041507': '2023-08-21',  # Black Flame Hyoh
    '100043707': '2023-10-22',  # Rhus -Esper of Destruction-
    '100043907': '2023-10-31',  # Paladin of Grandshelt
    '204001805': '2019-06-21',  # Rubicante
    '204001904': '2019-06-21',  # Barbariccia
    '204002705': '2019-06-21',  # Ceodore
    '204002805': '2019-06-21',  # Ursula
    '210003107': '2023-12-20',  # Burning Blitz Soul Wakka
    '339001007': '2023-11-10',  # Alaya Rundall
    '810000107': '2026-11-30',
    '810000207': '2026-11-30',
    '810000307': '2026-11-30',
    '810000407': '2026-11-30',
    '810000507': '2026-11-30',
    '810000607': '2024-11-20',  # Careena
    '810000707': '2024-11-20',  # Val
    '810000907': '2024-11-30',  # Natural Charisma Laguna
    '810001007': '2024-11-30',  # SeeD Elite Squall
    '810001107': '2024-12-09',  # Inherited Sorceress Power Rinoa
    '810001307': '2026-11-30',
    '810001507': '2026-11-30',
    '810001607': '2026-11-30',
    '810001707': '2026-11-30',
    '810001807': '2026-11-30',
    '810001907': '2026-11-30',
    '810002007': '2026-11-30',
    '810002107': '2026-11-30',
    '810002207': '2026-11-30',
    '810002307': '2026-11-30',
    '810002407': '2026-11-30',
    '810002507': '2026-11-30',
    '810002707': '2026-11-30',
    '810002807': '2026-11-30',
    '810002907': '2026-11-30',
    '810003007': '2026-11-30',
    '810003207': '2026-11-30',
    '810003307': '2026-11-30',
    '810003407': '2026-11-30',
    '810003507': '2026-11-30',
    '810003607': '2026-11-30',
    '810003707': '2026-11-30',
    '810003807': '2026-11-30',
    '810003907': '2026-11-30',
    '810004007': '2026-11-30',
    '810004107': '2026-11-30',
    '810004307': '2026-11-30',
    '810004407': '2026-11-30',
    '810004507': '2026-11-30',
    '810004607': '2026-11-30',
    '810004707': '2026-11-30',
    '810004807': '2026-11-30',
    '810004907': '2026-11-30',
    '810005007': '2026-11-30',
    '891000000': '2024-08-31',  # Rain -Revenge of the Lost Nation-
    '891000002': '2024-08-31',  # Lasswell -Revenge of the Lost Nation-
    '891000004': '2024-09-11',  # Fina -Revenge of the Lost Nation-
    '891000006': '2024-11-30',  # Ashal
    '891000008': '2024-09-20',  # KOG -Revenge of the Lost Nation-
    '891000012': '2026-11-30',
    '891000016': '2024-06-20',  # Light of Hope Onion Knight
    '891000024': '2024-06-20',  # Esper's Hidden Power Terra
    '891000030': '2026-11-30',
    '891000034': '2024-06-20',  # Star Traveller Tifa
    '891000036': '2026-11-30',
    '891000042': '2026-11-30',
    '891000048': '2024-11-20',  # Lightning - Defiers of Fate
    '891000054': '2026-11-30',
    '891000056': '2024-06-20',  # Traveler from the Blue Planet Claude
    '891000060': '2024-06-20',  # Girl with Healing Powers Rena
    '891000064': '2024-06-20',  # Innocent Inventor Precis
    '891000068': '2026-11-30',
    '892000000': '2024-06-20',  # Traitor to the Empire Celes
    '892000004': '2024-08-31',  # Nameless Shadow
    '892000008': '2024-06-20',  # Truth's Journey Cloud
    '892000022': '2026-11-30',
    '892000024': '2024-11-20',  # Brave Dragoon Fang
    '892000030': '2024-08-31',  # Chosen King's Guide Lunafreya
    '892000034': '2026-11-30',
    '892000040': '2024-06-20',  # Red XIII, Descendant of the Proud Tribe
    '892000044': '2024-06-20',  # Neilikka -Esper of Destruction-
})


def _full_dir(base: Path) -> Path | None:
    root = Path(base).resolve()
    folder = root / 'summon' / 'full'
    if not folder.is_dir():
        return None
    if not folder.resolve().is_relative_to(root):
        raise ValueError('Summon metadata escapes the server content tree: summon/full')
    return folder


def _read_contained(base: Path, relative: str) -> bytes:
    root = Path(base).resolve()
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError('Summon metadata escapes the server content tree: ' + relative)
    return path.read_bytes()


def load_banners(base: Path, *, object_hook=None, with_hashes: bool = False):
    """Load the 175 additive banner definitions from base/summon/full/ if present."""
    if _full_dir(base) is None:
        return ([], {}) if with_hashes else []
    banners, hashes = [], {}
    for bid in LATE_JP_BANNER_IDS:
        relative = f'summon/full/{bid}.json'
        raw = _read_contained(base, relative)
        if with_hashes:
            hashes[relative] = hashlib.sha256(raw).hexdigest()
        banners.append(json.loads(raw, object_hook=object_hook))
    return (banners, hashes) if with_hashes else banners


def load_art_overrides(base: Path, *, object_hook=None, with_hashes: bool = False):
    """Load English banner art overrides for authored Box Summons missing `art`."""
    if _full_dir(base) is None:
        return ({}, {}) if with_hashes else {}
    overrides, hashes = {}, {}
    for bid in AUTHORED_ART_HYDRATION_IDS:
        relative = f'summon/full/{bid}.json'
        raw = _read_contained(base, relative)
        if with_hashes:
            hashes[relative] = hashlib.sha256(raw).hexdigest()
        doc = json.loads(raw, object_hook=object_hook)
        art = doc.get('art') if isinstance(doc, dict) else None
        if isinstance(art, dict) and art:
            overrides[bid] = art
    return (overrides, hashes) if with_hashes else overrides
