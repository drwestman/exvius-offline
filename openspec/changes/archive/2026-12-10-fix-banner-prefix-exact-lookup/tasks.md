# Tasks

## 1. Banner-Prefix Exact CDN Lookup

- [x] 1.1 Update CDN overlay and CDN root exact lookup in `source/server/capture_server.py` so `banner/`-prefixed requests check `(rel, rel[7:])` through `safe_join` before version-token or basename fallbacks, and verify the regression test `test_given_bundle_banner_and_tile_when_fetched_then_serve_exact_locale_without_basename_shadowing` in `source/exvius/test_ios_server.py` passes.
- [x] 1.2 Run the `source/exvius/test_ios_server.py` test suite and `openspec validate "fix-banner-prefix-exact-lookup" --strict` to verify no regressions and a valid change specification.

## Workflow follow-up

- Verify the change against the working tree (`openspec verify`) and archive once reviewed.
