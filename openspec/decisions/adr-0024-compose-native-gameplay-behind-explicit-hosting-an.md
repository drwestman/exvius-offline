# ADR-0024: Compose native gameplay behind explicit hosting and a single runtime lease

## Status

accepted (auto-accepted, unreviewed)

**Domains**: battle

## Context

First extract cohesive command and startup preparation responsibilities from high-risk coordinators. Then keep the accepted hello transport as the default and add explicit prepared gameplay composition using the canonical encrypted handler, one runtime lock, validated assets and complete listener lifecycle.

## Decision

Compose native gameplay behind explicit hosting and a single runtime lease

## Consequences

Preserve all existing commands and legacy handler behavior. Gameplay startup does not download or prepare assets and requires an explicitly initialized campaign. Bind every listener before readiness, drain active game requests before releasing engine resources, and distinguish gameplay identity from connection-only reuse.

> Recorded by openlore decisions on 2026-12-28
> Decision ID: 73dc63f4


