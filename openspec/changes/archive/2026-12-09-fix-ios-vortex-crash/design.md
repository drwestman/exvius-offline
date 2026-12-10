# Design

## Context

See [proposal.md](proposal.md) for the physical iPhone crash evidence and [specs/ios-server/spec.md](specs/ios-server/spec.md) for the updated capability contract.

In stock FFBE's `F_RESOURCE_MST`, only 56 `.cpk` files (68 rows including `.acb`/`.usm`) carry `PRE_TUTO`, `TUTO`, or `tuto` phases in `81fTkEDP`, while 382 `.cpk` files carry `''` (empty phase). On iOS, `CriUtilFileLoader::loadLastingBindCpk` runs at boot and after `InitialDownloadScene`, binding `PRE_TUTO`/`TUTO` CPKs persistently. When `PIPELINE_VERSION = 7/8` introduced `cpk_foreground_policy.ALL_CPKS` (`promote_empty_phase=True`), total `PRE_TUTO + TUTO` rows jumped from 106 (Gen 10) to 452 (Gen 11–16), pushing `spdungeon1.cpk` (`6108101`) to index 396 — beyond iOS's per-process open-file-descriptor limit (`RLIMIT_NOFILE = 256`) and CRI FS lasting-binder capacity. As a result, `spdungeon1.cpk` failed to bind on boot and `GateScene` crashed with `EXC_BAD_ACCESS` at `0x25da50` (`Failed to load texture` -> `LayoutUtils::getOrCreateSpriteBatchNode` returning `nullptr`).

## Goals / Non-Goals

**Goals:**
- Reduce `PRE_TUTO + TUTO` `.cpk` count in `F_RESOURCE_MST` from 444 back to ~99 (111 total rows; `spdungeon1.cpk` at CPK index ~83), safely within iOS's 256 open-FD and CRI FS lasting-binder limits.
- Preserve full drift auditing and version bumping (`audit_all_cpks=True`) across all 439 non-Vortex CPKs so no stock-drifted CPK breaks when downloaded in the background or on demand.
- Keep `DEFINE` banner packs (`banner2_common.cpk`, `banner_home1.cpk`, `banner2.cpk`), synchronous menu/unit packs, `spdungeon1_common.cpk`, and `spdungeon1.cpk` promoted to `'TUTO'`.
- Publish cleanly via `PIPELINE_VERSION = 10` (`POLICY_VERSION = 3`) while carrying forward all unchanged tables, sounds, `spdungeon1.cpk`, and bumped `upfront_packs`.

**Non-Goals:**
- Patching the stock iOS binary or changing `RLIMIT_NOFILE`.
- Splitting Vortex banners out of `spdungeon1.cpk` into `spdungeon2.cpk` (stock `spdungeon2.cpk` holds `explore_banner_*` and `memory_plate_*`, not Vortex event banners).
- Removing the explicit `ALL_CPKS`, `ALL_EMPTY_CPKS`, or `LEGACY_MENU_AND_UNITS` policy descriptors or `ResourceAllDownloadRequest` (`i0d5n1Dp`).

## Decisions

### 1. Make `BOUNDED_FOREGROUND_CPKS` the default foreground CPK policy (`DEFAULT_POLICY`)
- **Choice**: Define `BOUNDED_FOREGROUND_CPKS = ForegroundCpkPolicy(name='bounded-foreground-cpks', promote_empty_phase=False, promote_define_phase=True, audit_all_cpks=True)` and alias `DEFAULT_POLICY = BOUNDED_FOREGROUND_CPKS` in `source/ios_server/cpk_foreground_policy.py`. Add `'spdungeon1_common.cpk'` to `MENU_PACKS`. Switch the default `cpk_policy` argument in `cpk_foreground_policy.py`, `native_tables.py`, `upfront_resources.py`, and `preparation.py` from `ALL_CPKS` to `DEFAULT_POLICY`.
- **Rationale**: Keeps `PRE_TUTO + TUTO` CPKs at 99 (matching working Gen 10's ~95 + 3 `DEFINE` banners + `spdungeon1_common.cpk`) so `CriUtilFileLoader::loadLastingBindCpk` binds `spdungeon1.cpk` reliably, while preserving `audit_all_cpks=True` so every drifted background CPK remains corrected in `F_RESOURCE_CHECKSUM_MST` / `F_RESOURCE_VERSION_MST_LOCALIZE` / `upfront_packs`.
- **Alternatives considered**:
  - *Keeping `ALL_CPKS` and splitting `spdungeon1.cpk` into `spdungeon2.cpk`*: Tested on physical iPhone (Gen 16) and disproven by `report-ac8c27351ef346df9fe2d087d5919ea3.json` — `spdungeon1.cpk` still failed to load `event_4211.png` and `event_818.png` even at 1,900 files / 95 KB TOC / 227 MB.
  - *Reverting to `LEGACY_MENU_AND_UNITS` (`audit_all_cpks=False`, `promote_define_phase=False`)*: Would drop drift protection for the 16 non-menu drifted CPKs (`monster`, `beast`, `item`, `battleEffect`, `visioncard`, etc.) and drop `DEFINE` banner promotion unnecessarily.

### 2. Bump `POLICY_VERSION = 3` and `PIPELINE_VERSION = 10`
- **Choice**: Advance `cpk_foreground_policy.POLICY_VERSION = 3` and `native_tables.PIPELINE_VERSION = 10`.
- **Rationale**: Ensures `verify-data` marks prior `ALL_CPKS` snapshots stale and `prepare-data` publishes a new `F_RESOURCE_MST` generation while schema-6 content-preserving versioning reuses unchanged tables, sounds, `spdungeon1.cpk`, and bumped `upfront_packs`.

## Risks / Trade-offs

- **[Risk] Unpromoted background CPKs (`monster*`, `battlebg*`, `area*`, `LBMovie*`, etc.) download in background/on-demand instead of blocking on `InitialDownloadScene`** → Mitigation: This is stock FFBE's intended design to stay within iOS's 256-FD lasting-bind limit; synchronous UI/menu/unit/banner/Vortex CPKs remain upfront `TUTO`, all 439 CPKs remain drift-audited/version-bumped, and `ResourceAllDownloadRequest` (`i0d5n1Dp`) remains available for explicit Download-All.
- **[Risk] Upgrading from Gen 16 (which had two Vortex packs `spdungeon1.cpk` + `spdungeon2.cpk`) back to single-pack `spdungeon1.cpk`** → Mitigation: `spdungeon2.cpk` returns to `upfront_resources` cleanly; verify `prepare-data` handles the transition from Gen 16 without errors (or ensures `spdungeon2.cpk` version/size is valid on disk). Note: on the user's phone, `Ver360026_spdungeon2.cpk` was downloaded during Gen 16; when `F_RESOURCE_VERSION_MST_LOCALIZE` points `108102` back to stock `Ver26_spdungeon2.cpk` (or if `108102` is bumped? Wait: `26 < 360026` — on iOS, if `Ver26_spdungeon2.cpk` is not on disk, iOS checks `Ver26_spdungeon2.cpk` and downloads it or reuses it, and `capture_server.py` serves `Ver26_spdungeon2.cpk` cleanly!).

## Migration Plan

1. Update `cpk_foreground_policy.py`, `native_tables.py`, `upfront_resources.py`, `preparation.py`, and test suites.
2. Run all iOS test suites to verify zero regressions.
3. Run `prepare-data --vortex-art --sounds` and `verify-data` to publish generation 17 with bounded `PRE_TUTO + TUTO` (~99 CPKs) and single-pack `spdungeon1.cpk`.
4. Launch the iOS server (with `EXVIUS_CLIENT_REPORTS=1` optionally) and verify on the physical iPhone that tapping Vortex opens `GateScene` without crashing.
5. **Rollback**: Atomic pointer revert of `assets/tables/current.json` or reverting the commit and re-running `prepare-data`.
