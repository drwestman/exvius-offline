# Proposal

## Why

Tapping the Vortex icon on physical iOS (`FF EXVIUS 9.1.0`) crashes immediately on `GateScene` with `EXC_BAD_ACCESS` / `SIGSEGV` at address `0x0` (image offset `0x25da50`, virtual call on a `nullptr` Cocos2d node). Decrypted iOS client diagnostic reports (`report-a3a87f5b...`, `report-4870eba3...`, and `report-ac8c2735...`) confirm that `GateScene` fails to load the first active event banner texture (`jp_event_6210_en.png` on Nov 23, `event_clash_of_wills.png` on Nov 24, `event_4211.png` and `event_818.png` on Dec 9), causing `LayoutUtils::getOrCreateSpriteBatchNode` to return `nullptr` and immediately crash.

Diffing the last pre-crash generation (Gen 10) against the first crashing generation (Gen 11, published Nov 23 at 17:25, 97 minutes before the first `0x25da50` crash at 19:02) proves that `spdungeon1.cpk` and sound banks were unchanged: the sole regression was `cpk_foreground_policy.ALL_CPKS` promoting all 382 empty-phase `.cpk` rows in `F_RESOURCE_MST` to `81fTkEDP = 'TUTO'`. That jumped total `PRE_TUTO + TUTO` rows from 106 (Gen 10) / 73 (Gen 7) to 452 and pushed `spdungeon1.cpk` (`6108101`) to index 396. On iOS, `CriUtilFileLoader::loadLastingBindCpk` permanently binds `PRE_TUTO`/`TUTO` CPKs at startup; 452 lasting-bound CPKs exhaust iOS's per-process open-file-descriptor limit (`RLIMIT_NOFILE = 256`) and CRI FS binder slots, leaving `spdungeon1.cpk` unbound even after a clean 501-file redownload and even when `spdungeon1.cpk` is shrunk below working Gen 4/7 sizes.

## What Changes

- Introduce `cpk_foreground_policy.BOUNDED_FOREGROUND_CPKS` (`POLICY_VERSION = 3`) and make it the default foreground CPK policy (`DEFAULT_POLICY`) at `PIPELINE_VERSION = 10`.
- Restrict `TUTO` foreground promotion in `F_RESOURCE_MST` to synchronous startup/menu/unit/banner/Vortex packs (`EARLY_PACKS`, `MENU_PACKS` including `spdungeon1_common.cpk`, `UNIT_ART_PACK`, `DEFINE` banner CPKs, and `spdungeon1.cpk` via `vortex_art`), keeping total `PRE_TUTO + TUTO` CPKs at ~99 (111 total rows, `spdungeon1.cpk` at CPK index ~83) — safely below iOS's 256 open-FD and CRI FS lasting-binder limits.
- Keep `audit_all_cpks=True` on `BOUNDED_FOREGROUND_CPKS` so all 439 non-Vortex CPKs continue to be audited for size/SHA-256 drift and version-bumped into `upfront_packs` when drifted, while leaving bulk background/on-demand CPKs (`LBMovie*`, `beastMovie*`, `battlebg*`, `area*`, `monster*`, `beast*`, etc.) at empty phase `''`.
- Keep all canonical Vortex artwork in `spdungeon1.cpk` (no split into `spdungeon2.cpk`, which stock iOS uses for explore/memory-plate banners).
- Update iOS foreground CPK and preparation tests and publish a new schema-6 generation via `prepare-data --vortex-art --sounds`.

## Capabilities

### New Capabilities
<!-- None; this change modifies an existing iOS server capability. -->

### Modified Capabilities
- `ios-server`: Update `PromoteAllVersionedCpksToForegroundDownload` so `PIPELINE_VERSION = 10` (`cpk_foreground_policy.BOUNDED_FOREGROUND_CPKS` / `DEFAULT_POLICY`) bounds `TUTO` promotion in `F_RESOURCE_MST` to synchronous upfront packs (including `DEFINE` banners, `spdungeon1_common.cpk`, and `spdungeon1.cpk`) so `CriUtilFileLoader::loadLastingBindCpk` stays within iOS's lasting-bind FD/binder budget while retaining full non-Vortex CPK drift auditing and explicit `ALL_CPKS` / `ALL_EMPTY_CPKS` / `LEGACY_MENU_AND_UNITS` policy descriptors.

## Impact

- Affected code: `source/ios_server/cpk_foreground_policy.py`, `source/ios_server/native_tables.py`, `source/ios_server/upfront_resources.py`, `source/ios_server/preparation.py`, `source/exvius/test_ios_foreground_cpk_download.py`, `source/exvius/test_ios_full_tables.py`, and `source/exvius/test_ios_preparation.py`.
- No changes to the stock iOS binary, save format, campaign state, Vortex CPK layout, or legacy server behavior.
- Physical iPhone verification after `prepare-data --vortex-art --sounds` will confirm `F_RESOURCE_MST` updates and tapping Vortex opens `GateScene` cleanly.
