# Proposal

## Why

Opening the Vortex on stock iOS fails immediately with `CPK_LOAD_ERROR` (`"A loading error has occurred."`) after the `v0.2.13` / `r57` upstream sync (`ca5b946`). Upstream `content-r44` replaced the retail masked `Ver461_spdungeon1.cpk` with an unmasked CPK (`CPK \xff\x00\x00\x00`, `TotalFiles=1238`, `Sorted=0`), and `source/ios_server/cpk.py:rebuild()` copied the unmasked `0xff` header flag onto its newly XOR-masked `@UTF` header while leaving `TotalFiles` stale at `1238` (vs. `Files=2213`) and `Sorted=0`; `cpk.inspect()` also failed to validate flag/mask consistency or `TotalFiles`.

## What Changes

- **Fix CPK header emission in `source/ios_server/cpk.py` (`rebuild()`)**:
  - Write explicit masked chunk flag `0` (`struct.pack('<IQ', 0, len(built_header))`) on the `CPK ` chunk to match `mask(built_header)` (matching `TOC `), instead of copying `raw[4:8]` from the source archive.
  - Keep `TotalFiles` aligned with `len(entries)` whenever stored as a non-zero column, and set `Sorted=1` to match the case-insensitively sorted TOC emitted by `rebuild()`.
- **Tighten CPK structural validation in `source/ios_server/cpk.py` (`_inspect()`)**:
  - Validate that `CPK ` and `TOC ` chunk flags (`head[4:8]`) strictly match payload masking (`0x00000000` with masked `@UTF`, `0x000000ff` with unmasked plaintext `@UTF`).
  - Validate that `TotalFiles` is `0` or equals `Files`.
- **Advance Vortex art pipeline & preserve incremental upgrade in `source/ios_server/vortex_art.py`**:
  - Bump `vortex_art.PIPELINE` from `4` to `5` so existing snapshots built with the broken header fail staleness checks (`verify-data`, `check-update`, `open_prepared`) and publish a bumped `spdungeon1.cpk` version on `prepare-data`.
  - Allow `vortex_art.load()` to read pre-pipeline-5 snapshots (`source['pipeline'] < 5`) without failing the new strict header check so `prepare-data` / `update` can upgrade existing Generation 23 installations in place without discarding carried-forward versions for unchanged tables, sounds, and upfront CPKs.
- **Add regression tests in `source/exvius/test_ios_vortex_art.py`**:
  - Cover rebuilding from an unmasked (`0xff`) source CPK with `TotalFiles > 0` and `Sorted = 0`, rejecting mismatched chunk flag/mask and stale `TotalFiles` in `inspect()` / `inspect_stream()`, and upgrading a pre-pipeline-5 snapshot to pipeline 5 while preserving carried-forward versions.

## Capabilities

### New Capabilities

<!-- None: all behavioral updates belong to the existing `ios-server` capability. -->

### Modified Capabilities

- `ios-server`: Require `cpk.rebuild()` to emit consistent masked `CPK ` chunk flags (`0x00000000`), synchronized `TotalFiles`, and `Sorted=1` even from unmasked (`0xff`) source packs; require `cpk.inspect()` / `cpk.inspect_stream()` to reject chunk flag/mask contradictions and `TotalFiles`/`Files` mismatches; bump Vortex art `PIPELINE` to `5` while allowing `prepare-data` to upgrade pre-pipeline-5 snapshots incrementally.

## Impact

- `source/ios_server/cpk.py`: `_inspect()`, `inspect()`, `inspect_stream()`, `rebuild()`.
- `source/ios_server/vortex_art.py`: `PIPELINE` (`4` -> `5`), `load()`.
- `source/exvius/test_ios_vortex_art.py`: unit and preparation-upgrade regression tests (synthetic fixtures only).
- **Operational recovery**: Re-running `prepare-data --vortex-art --sounds` (or `Update_Exvius_iOS_Data.command`) publishes a new generation that bumps only `spdungeon1.cpk` and its two resource tables (`F_RESOURCE_VERSION_MST_LOCALIZE`, `F_RESOURCE_CHECKSUM_MST`), avoiding a full table/sound re-download on the iPhone.
