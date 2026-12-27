# Design

## Context

See `proposal.md` for motivation. Static inspection of all 5,827 CPK archives in `source/out/browser-data/client/files` established three universal CRI CPK invariants in FFBE:

1. Every `CPK ` and `TOC ` chunk header has bytes `[4:8]` (`<I` mask flag) strictly paired with payload masking: `0x00000000` with XOR-masked `@UTF` (2,773 files) or `0x000000ff` with unmasked plaintext `@UTF` (3,054 files). Zero files mix flags and masking.
2. Every archive has `TotalFiles in (0, Files)` (0 exceptions across 5,827 files).
3. Every masked retail archive (`flag == 0`) has `Sorted == 1`, with entries ordered by `FileName.upper()`.

Upstream `content-r44` replaced retail `Ver461_spdungeon1.cpk` (`flag=0x00`, `TotalFiles=0` via `0x10` zero column, `Sorted=1`) with an unmasked archive (`flag=0xff`, `TotalFiles=1238` via `0x50` per-row column, `Sorted=0`). `source/ios_server/cpk.py:rebuild()` copied `raw[4:8]` verbatim onto `mask(built_header)`, never updated `TotalFiles` or `Sorted`, and `cpk._inspect()` never checked chunk flags or `TotalFiles` because `_walk()` auto-detects `@UTF`.

Additionally, existing installations already have a published Generation 23 (`vortex_art.PIPELINE == 4`) containing the broken `Ver420461_spdungeon1.cpk`. `preparation.prepare_data()` calls `load_prepared()` -> `vortex_art.load()` before building the next generation so unchanged tables, sounds, and upfront CPKs retain their carried-forward versions.

## Goals / Non-Goals

**Goals:**
- Emit strictly compliant CRI masked CPK headers from `cpk.rebuild()` regardless of whether the source CPK uses masked (`0x00`) or unmasked (`0xff`) `@UTF` tables, per-row `TotalFiles`, or `Sorted=0`.
- Enforce chunk flag/mask consistency and `TotalFiles in (0, Files)` in `cpk._inspect()` (covering both `inspect()` and `inspect_stream()`).
- Invalidate existing pipeline-4 snapshots on `verify-data`, `check-update`, and `open_prepared`, while allowing `prepare-data` / `update` to upgrade an existing pipeline-4 generation in place with minimal client download impact (only `spdungeon1.cpk` + `F_RESOURCE_VERSION_MST_LOCALIZE` + `F_RESOURCE_CHECKSUM_MST`).

**Non-Goals:**
- Changing the encoding format of rebuilt packs from masked (`0x00`) to unmasked (`0xff`) — masked (`0x00`) matches generations 1–21 and retail iOS `Ver0_spdungeon1.cpk`.
- Modifying upstream CPKs in `source/out/browser-data` or rewriting `upfront_packs` blobs (all 69 unmasked upfront CPKs already satisfy `(0xff, plain @UTF)` and `TotalFiles in (0, Files)`).
- Changing `source/ios_server/preparation.py` snapshot schema version (remains schema 6).

## Decisions

### 1. Always emit masked `CPK ` chunk flag `0` and synchronize `TotalFiles` and `Sorted` in `cpk.rebuild()`
- **Decision**:
  - Replace `b'CPK ' + raw[4:8] + struct.pack('<Q', len(built_header)) + mask(built_header)` with `b'CPK ' + struct.pack('<IQ', 0, len(built_header)) + mask(built_header)`, matching line 273's `b'TOC ' + struct.pack('<IQ', 0, len(toc)) + mask(toc)`.
  - In `header.update(...)`, set `TotalFiles=len(entries)` when `'TotalFiles' in header` and `Sorted=1` when `'Sorted' in header`. Because `encode_table()` writes per-row values only for `storage == 0x50`, retail packs whose `TotalFiles` column has `storage == 0x10` (zero) naturally keep `TotalFiles=0`, while packs with `0x50` (like `content-r44`'s `Ver461_spdungeon1.cpk`) emit `TotalFiles=len(entries)`. If a source header stores a non-zero constant (`0x30`) for `TotalFiles` or `Sorted != 1`, promote that column to `0x50` alongside `FileSize`/`TotalDataSize` so the updated value is persisted.
- **Rationale**: Keeps generated packs 100% consistent with retail masked CRI CPK layout (generations 1–21) and requires no changes to `encode_table()`.
- **Alternative considered**: Preserving unmasked `0xff` encoding whenever the input is unmasked — rejected because `cpk.py`'s docstring and `PreserveNativeBannerPackLayout` specify masked UTF tables, and keeping one canonical output format simplifies validation and testing.

### 2. Validate chunk mask flags and `TotalFiles` in `cpk._inspect()` with an explicit opt-out for legacy pipeline-4 loads
- **Decision**:
  - Add `allow_legacy_header: bool = False` to `_inspect()`, `inspect()`, and `inspect_stream()`.
  - Inside `chunk(offset, tag)` in `_inspect()`, unpack `flag = struct.unpack_from('<I', head, 4)[0]`. When `not allow_legacy_header`:
    - Require `flag in (0, 0xff)`.
    - Require `(flag == 0xff) == (payload[:4] == b'@UTF')` (so `0x00` must be masked and `0xff` must be plaintext `@UTF`).
  - After validating `header['Files'] == len(entries)`, when `not allow_legacy_header`, require `header.get('TotalFiles', 0) in (0, header['Files'])`.
  - In `vortex_art.load()`, pass `allow_legacy_header=(source['pipeline'] < 5)` to `cpk.inspect_stream()`. Every other call (`cpk.inspect()`, `cpk.rebuild()`, `vortex_art.validate()`, `vortex_art.collect()`, `vortex_art.inspect()`, and `vortex_art.load()` for `pipeline >= 5`) uses the strict default `allow_legacy_header=False`.
- **Rationale**: Enforces strict validation on all new builds, source inspections, and pipeline-5+ loads while allowing `prepare_data()`'s initial `load_prepared(config)` to read an existing pipeline-4 manifest and carry forward unchanged table/sound/upfront versions. Because `vortex_art.PIPELINE` bumps from `4` to `5`, `open_prepared()` and `verify_data()` still unconditionally reject any pipeline-4 snapshot via fingerprint mismatch, so a corrupt pipeline-4 pack can never be served.
- **Alternative considered**: Rejecting pipeline-4 packs in `load_prepared()` and requiring operators to delete `current.json` — rejected because deleting `current.json` discards carried-forward versions and forces the iPhone to re-download ~2.6 GB of unchanged tables and sound banks.

### 3. Bump `vortex_art.PIPELINE` from `4` to `5`
- **Decision**: Increment `PIPELINE = 5` in `source/ios_server/vortex_art.py`.
- **Rationale**: `vortex_art.PIPELINE` is embedded in `provenance` -> `manifest['fingerprint']`. Bumping it guarantees `check-update`, `verify-data`, and `open_prepared` flag existing Generation 23 as stale and trigger `prepare-data` to rebuild `spdungeon1.cpk` with a monotonically higher version (e.g., `Ver420461` -> `Ver440461`) so the iOS client downloads the repaired archive.

## Risks / Trade-offs

- **[Risk] Another test fixture in `source/exvius/test_ios_*.py` constructs a synthetic CPK with a non-standard `CPK ` flag or nonzero `TotalFiles` that disagrees with `Files`** -> **Mitigation**: Run the full synthetic `test_ios_*.py` suite to verify all existing fixtures satisfy the strict invariants and update any malformed synthetic fixture if needed.
- **[Risk] Existing `vortex_art.load()` tests expect `pipeline=4` snapshots with corrupted headers to fail** -> **Mitigation**: Check `test_ios_vortex_art.py` assertions around `pipeline` and verify corruption tests fail on size/SHA-256/MD5/structural bounds as before; add explicit tests showing that `pipeline=5` rejects header flag/mask and `TotalFiles` corruption while `pipeline=4` passes `load_prepared` for upgrade and fails `verify_data` / `open_prepared` via fingerprint mismatch.
- **[Risk] Unmasked source CPKs in future upstream packs use `Sorted` or `TotalFiles` with constant (`0x30`) storage** -> **Mitigation**: Promote any constant-storage `TotalFiles` (when non-zero) or `Sorted` (when `!= 1`) column to `0x50` in `rebuild()` so the rebuilt header always encodes the exact values.

## Migration Plan

1. Implement fixes in `source/ios_server/cpk.py` and `source/ios_server/vortex_art.py` and pass all synthetic unit tests.
2. On the host Mac, run `prepare-data --vortex-art --sounds` (or `Update_Exvius_iOS_Data.command`) to publish the new generation (bumping only `spdungeon1.cpk` and its two resource tables).
3. Restart the iOS server and verify on the iPhone that the upfront download fetches the bumped `spdungeon1.cpk` and entering the Vortex succeeds without `CPK_LOAD_ERROR`.
4. Rollback: pointing `assets/tables/current.json` to an earlier generation restores the prior snapshot atomically (immutable generation directories are never mutated).
