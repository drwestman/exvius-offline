"""Add the Material Shop item icons to the client item cpk.

The 16 material items (360000000 … 360005100) resolve their art by the file name `item_<icon id>.png`.
In the JP item master every one of them uses icon `item_1040833.png`, which already exists inside
`common_lang/sd/item/Ver26_item2_common.cpk`. This adds that same picture under the ids the shop rows
reference, so the exchange rows stop drawing blank tiles.

Every existing entry is kept as it is; only the missing names are added.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'vendor' / 'python'))
import cricodecs  # noqa: E402
import cricodecs.cpk as cpk  # noqa: E402

CPK = ROOT / 'data/client/files/common_lang/sd/item/Ver26_item2_common.cpk'
SOURCE_ICON = 'item_1040833.png'
ADD = ['360000000', '360000300', '360000400', '360000500', '360001000', '360001300', '360001800',
       '360001900', '360002200', '360002500', '360002800', '360003100', '360003600', '360004300',
       '360004700', '360005100']


def main():
    backup = ROOT / 'backup/engine-snapshots/material-icons-20261118'
    backup.mkdir(parents=True, exist_ok=True)
    if not (backup / CPK.name).exists():
        shutil.copy2(CPK, backup / CPK.name)

    table = cpk.Cpk.load(str(CPK))
    infos = table.file_infos()
    source = None
    for index, entry in enumerate(infos):
        if entry.filename == SOURCE_ICON:
            source = table.file_bytes(index)
            break
    if source is None:
        raise SystemExit('icon %s not in cpk' % SOURCE_ICON)

    have = {entry.filename for entry in infos}
    added = 0
    for item in ADD:
        name = 'item_%s.png' % item
        if name in have:
            continue
        table.add_bytes(source, name)
        added += 1
    print('added entries:', added)
    body = table.save_bytes()
    CPK.write_bytes(body)

    check = cpk.Cpk.load(str(CPK))
    names = {entry.filename for entry in check.file_infos()}
    missing = [i for i in ADD if 'item_%s.png' % i not in names]
    print('entries now:', len(names), '| missing:', missing, '| bytes:', len(body))


if __name__ == '__main__':
    main()
