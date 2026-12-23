# Proposal

## Why

Every prepared iOS gameplay start calls `home_banners.current()`, which checks source freshness and validates bound output images. A disposable read-only baseline against the current prepared corpus measured a 1.401 s median call (1.401–1.418 s); `banner_fit.inspect()` decoded all 787 unchanged source PNGs and accounted for 1.146 s cumulative profiled time. This is startup validation cost, not a measured physical-iPhone delay.

## What Changes

- During startup freshness verification, keep hashing every contained source PNG and verifying every bound output blob, but skip full pixel decompression for sources whose selected path and SHA-256 match the validated snapshot. Use Pillow's non-decoding PNG validation to recheck format, structure, and dimensions.
- Continue full PNG decoding and validation for explicit preparation, standalone source inspection, and any changed or newly available image; changed inputs still fail stale and require explicit preparation.
- Add focused BDD/integration coverage for unchanged-image decode avoidance, same-size edits, missing/corrupt/escaping sources, exact snapshot/output parity, query immutability, and paired startup-validation benchmarks.

This is an internal optimization with no observable contract change. It does not add a persistent or process-wide cache, weaken content freshness/integrity checks, or change campaign, delivery, or preparation behavior.

## Capabilities

### New Capabilities

### Modified Capabilities

None. The existing `ios-server` home-art requirement remains unchanged; `.openspec.yaml` sets `skip_specs: true`.

## Impact

- **Execution path:** `source/exvius/macos_ios_server.py start` → `ios_server.cli.serve()` → `ios_server.hosting.Gameplay.start()` → `ios_server.engine.Engine.initialize(prepared=True)` → `ios_server.home_banners.current()` → source freshness inspection and `ImageArtifact` binding.
- **Production and tests:** `source/ios_server/home_banners.py`; `source/exvius/test_ios_home_banners.py` and startup integration coverage in `source/exvius/test_ios_hosting.py`. `source/ios_server/banner_fit.py` remains the full-validation oracle for preparation and changed images.
- **Baseline workload:** `.venv-ios/bin/python -B` 3.12.13; 787 selected source image paths (726 unique content hashes, 155,296,034 source bytes), plus the matching private snapshot's 726 output artifacts (141,612,500 bytes). One fresh child-process first call and two same-process repeats in each of five sequential workers; the OS filesystem cache was not flushed. The baseline uses the tracked shared corpus read-only and a generated snapshot under an auto-cleaned temporary private root; it creates no campaign save.
- **Baseline:** `home_banners.current()` median 1,401.185 ms first call (1,400.518–1,417.865 ms) and 1,389.885 ms same-process warm calls (1,387.812–1,399.872 ms). A separate traced run peaked at 7,418,318 Python-allocated bytes (not process RSS). `cProfile` attributed 1,145.679 ms cumulative to 787 calls of `banner_fit.inspect()` and 1,076.079 ms to Pillow image loading. A separate read-only audit observed no writes, sockets, engine imports, or save creation.
- **Implementation targets, not measured gains:** paired median `current()` at or below 500 ms and at least 60% lower than baseline, with unchanged source freshness and output-integrity checks. Keep changed/new PNG validation, cold and warm behavior, and serialized snapshot metadata identical. Python `tracemalloc` peak is dominated by `json.loads()` of `event_art.json` (~6.20 MiB before any PNG is inspected; measured total peak ~7.08 MiB), so a 4 MiB traced-peak cap is out of scope for this PNG-decode-only optimization (Pillow's decoded pixel buffers are mostly C-allocated outside `tracemalloc`).
- **Non-goals and compatibility:** no dependencies, API/CLI/JSON changes, full-corpus preparation redesign, cross-call cache, file-stat freshness shortcut, campaign/save/lock changes, asset byte/version changes, or legacy/Android/browser behavior changes. Host benchmarks do not prove physical-iPhone acceptance or end-to-end startup speedup.
