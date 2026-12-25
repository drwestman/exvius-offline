<!-- BEGIN OPENLORE (managed — edits inside this block will be overwritten) -->
<!-- openlore-fingerprint: 04a83b3578a6d6f5 -->
Where OpenLore hooks are wired, they push evidence about code you touch, and stay silent when they have nothing new.
For code you have not read in this session, `openlore orient "<task>"` returns its functions, callers, and specs in one lookup.
Record a significant design choice: `openlore decisions record --title "<decision>" --rationale "<why>"`.
In an indexed repository, the full digest is `.openlore/analysis/CODEBASE.md` by default; read it when a task needs it.
A tool reply may start with a freshness note (the Epistemic Lease); it is informational.
These steps use the `openlore` CLI, which works whether or not an OpenLore MCP server is registered.
<!-- END OPENLORE -->

<!-- openlore-decisions-instructions -->
## Architectural decisions

When making a significant design choice, call `record_decision` **before** writing the code.

Significant choices: data structure, library/dependency, API contract, auth strategy, module boundary, database schema, caching approach, error handling pattern.

```
record_decision({
  title: "Use JWTs for stateless auth",         // short imperative
  rationale: "Avoids session store in infra",   // why this choice
  consequences: "Tokens can't be revoked early", // trade-offs
  affectedFiles: ["src/auth/middleware.ts"],    // optional
  supersedes: "a1b2c3d4"                        // 8-char ID of prior decision being reversed
})
```

Decisions are consolidated in the background immediately after `record_decision` is called — the pre-commit gate reads the already-consolidated store and adds no LLM latency.

**Performance note**: if you skip `record_decision`, the gate detects unrecorded source changes at commit time and triggers a slow LLM extraction on the *next* commit (~10-30s). Calling `record_decision` proactively keeps every commit instant. Do not record trivial choices (variable names, formatting).
<!-- end-openlore-decisions-instructions -->

## Testing conventions

- Do not require running `source/exvius/test_local_game.py` in plans, task checklists, or verification gates (it depends on unpacked local `data/` assets not present in standard checkouts). Cover legacy engine behavior with synthetic fixtures (e.g., in `source/exvius/test_ios_server.py`) instead.
