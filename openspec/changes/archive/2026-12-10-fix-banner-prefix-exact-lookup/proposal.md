# Proposal

## Why

Client requests for locale-scoped bundle banner and tile assets arrive under a leading `/banner/` URL prefix (for example, `/banner/common_lang/sd/static_banner/bundle/shared.png` and `/banner/en/sd/static_banner/bundle/shared.png`), while the underlying CDN overlay and root store those files at their locale-relative paths without the `banner/` prefix (`common_lang/...`, `en/...`). Previously, `capture_server.py` only checked the literal relative path in `cdn_overlay` and `cdn_root`, missed both exact lookups, and fell through to the basename-indexed artwork fallback (`banner_art_index`), causing assets in different locale directories that share a filename to shadow one another.

## What Changes

- In `source/server/capture_server.py`, when a content request path starts with `banner/`, check both the literal relative path and the `banner/`-stripped relative path against `State.cdn_overlay` and `State.cdn_root` (with `safe_join` path containment) before falling through to version-token or basename artwork lookups.
- In `source/exvius/test_ios_server.py`, add an end-to-end regression test verifying that `/banner/common_lang/sd/static_banner/bundle/shared.png` and `/banner/en/sd/static_banner/bundle/shared.png` each return their exact locale-specific bytes without basename shadowing.

## Capabilities

### New Capabilities
<!-- None; this change extends CDN content lookup behavior in the existing server capability. -->

### Modified Capabilities
- `server`: Require CDN overlay and root exact lookups to try the `banner/`-stripped relative path for `banner/`-prefixed requests (after checking the literal relative path and while preserving path containment) before falling back to basename artwork lookup.

## Impact

- Affected code: `source/server/capture_server.py`, `source/exvius/test_ios_server.py`.
- Non-breaking: requests that already match a literal path under `cdn_overlay` or `cdn_root` keep priority, `safe_join` containment is preserved for every candidate path, and version-token and basename artwork fallbacks remain unchanged when no exact match exists.
