"""iOS-only additive late JP summon definitions and unit release dates.

Keeps legacy gacha_named.json and checksum-pinned content/upstream/* unchanged
while exposing the 63 v0.1.92 9400xxx banners from source/server/summon/full/.
"""
import hashlib
import json
from pathlib import Path
from types import MappingProxyType

LATE_JP_BANNER_IDS = (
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

# Release dates for the 30 non-material units in the 63 late JP banners that lack
# entries in unit_release.json / unit_release_global.json, preventing pool/exchange leaks.
LATE_JP_UNIT_DATES = MappingProxyType({
    '100041507': '2023-08-21',  # Black Flame Hyoh
    '100043907': '2023-10-31',  # Paladin of Grandshelt
    '204001805': '2019-06-21',  # Rubicante
    '204001904': '2019-06-21',  # Barbariccia
    '204002705': '2019-06-21',  # Ceodore
    '204002805': '2019-06-21',  # Ursula
    '810000607': '2024-11-20',  # Careena
    '810000707': '2024-11-20',  # Val
    '810000907': '2024-11-30',  # Natural Charisma Laguna
    '810001007': '2024-11-30',  # SeeD Elite Squall
    '810001107': '2024-12-09',  # Inherited Sorceress Power Rinoa
    '891000000': '2024-08-31',  # Rain -Revenge of the Lost Nation-
    '891000002': '2024-08-31',  # Lasswell -Revenge of the Lost Nation-
    '891000004': '2024-09-11',  # Fina -Revenge of the Lost Nation-
    '891000006': '2024-11-30',  # Ashal
    '891000008': '2024-09-20',  # KOG -Revenge of the Lost Nation-
    '891000016': '2024-06-20',  # Light of Hope Onion Knight
    '891000024': '2024-06-20',  # Esper's Hidden Power Terra
    '891000034': '2024-06-20',  # Star Traveller Tifa
    '891000048': '2024-11-20',  # Lightning - Defiers of Fate
    '891000056': '2024-06-20',  # Traveler from the Blue Planet Claude
    '891000060': '2024-06-20',  # Girl with Healing Powers Rena
    '891000064': '2024-06-20',  # Innocent Inventor Precis
    '892000000': '2024-06-20',  # Traitor to the Empire Celes
    '892000004': '2024-08-31',  # Nameless Shadow
    '892000008': '2024-06-20',  # Truth's Journey Cloud
    '892000024': '2024-11-20',  # Brave Dragoon Fang
    '892000030': '2024-08-31',  # Chosen King's Guide Lunafreya
    '892000040': '2024-06-20',  # Red XIII, Descendant of the Proud Tribe
    '892000044': '2024-06-20',  # Neilikka -Esper of Destruction-
})


def load_banners(base: Path, *, object_hook=None, with_hashes: bool = False):
    """Load the 63 additive 9400xxx banner definitions from base/summon/full/ if present."""
    root = Path(base).resolve()
    folder = root / 'summon' / 'full'
    if not folder.is_dir():
        return ([], {}) if with_hashes else []
    if not folder.resolve().is_relative_to(root):
        raise ValueError('Summon metadata escapes the server content tree: summon/full')
    banners, hashes = [], {}
    for bid in LATE_JP_BANNER_IDS:
        relative = f'summon/full/{bid}.json'
        path = root / relative
        if not path.resolve().is_relative_to(root):
            raise ValueError('Summon metadata escapes the server content tree: ' + relative)
        raw = path.read_bytes()
        if with_hashes:
            hashes[relative] = hashlib.sha256(raw).hexdigest()
        banners.append(json.loads(raw, object_hook=object_hook))
    return (banners, hashes) if with_hashes else banners
