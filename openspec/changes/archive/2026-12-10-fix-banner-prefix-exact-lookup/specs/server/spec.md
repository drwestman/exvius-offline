# Spec Delta

## ADDED Requirements

### Requirement: ResolveBannerPrefixExactAssets

For content requests whose relative path begins with `banner/`, CDN overlay and CDN root exact lookups SHALL try the literal relative path first and then the `banner/`-stripped relative path, validating every candidate against root containment, before falling back to version-token or basename artwork lookups.

#### Scenario: Serve locale-specific bundle assets without basename shadowing

- **GIVEN** a CDN root containing distinct files at `common_lang/sd/static_banner/bundle/shared.png` and `en/sd/static_banner/bundle/shared.png`
- **WHEN** the server receives GET requests for `/banner/common_lang/sd/static_banner/bundle/shared.png` and `/banner/en/sd/static_banner/bundle/shared.png`
- **THEN** `/banner/common_lang/sd/static_banner/bundle/shared.png` returns HTTP 200 with the `common_lang` file bytes
- **AND** `/banner/en/sd/static_banner/bundle/shared.png` returns HTTP 200 with the `en` file bytes without basename shadowing.

#### Scenario: Prefer literal banner path over stripped path

- **GIVEN** a CDN root or overlay containing both `banner/en/sd/static_banner/bundle/shared.png` and `en/sd/static_banner/bundle/shared.png`
- **WHEN** the server receives a GET request for `/banner/en/sd/static_banner/bundle/shared.png`
- **THEN** the server returns the literal `banner/en/sd/static_banner/bundle/shared.png` file rather than the stripped path.

#### Scenario: Preserve containment for stripped banner candidates

- **GIVEN** a CDN overlay or root where the `banner/`-stripped relative path resolves via symlink outside the permitted root
- **WHEN** the server receives a GET request for that `/banner/...` path
- **THEN** the escaping candidate is rejected and its bytes are not served.
