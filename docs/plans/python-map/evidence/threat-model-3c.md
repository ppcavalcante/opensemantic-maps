# Threat model 3c: the Gate 3 amendment C75–C76 (sf-threat-model, 2026-09-25)

**MODELED. There are 0 new threats and no new TM rows.** The review used design evidence only: C75 and C76, probe-6.md, threat-model-3b.md, and § Threat model with its C65 scope rule.

- **C75** adds no threat, and it cannot hide a site from recall.
  - The generator reads only the committed surface's `bases=` and the map. Changing those needs local write access, which C65 records as a limit, and TM8 already covers the surface's integrity.
  - Narrowing drops a subclass `S` only when an earlier class on `mro(S)` declares `X.m`. The oracle scores a site on such a receiver under `X.m` too (C63(1)).
  - If the generator's MRO and the oracle's MRO disagree, the oracle row stays, so the miss shows up in recall (A2 intact).
  - The residual risk is the two C3-failure classes, whose fallback order may differ from mypy's.
  - A class missing from the surface can only shorten an MRO, which makes the rule match more, not less.
  - Probe-6 v1 lost 0 true sites.
- **C76** adds no threat.
  - The added `pattern-not-inside` is built from repo-authored map and surface ids.
  - A corpus self-assignment can only remove a match. That is a precision and recall question, not a C65 blocker.
  - The only site it could lose is a real `p = p.copy(d)` on an untyped `p`, which the name-only branch reached only through its own right-hand side. Typed, constructed and chained receivers still reach such sites, and the oracle row stays.
  - Probe-6 v1+2s lost 0 true sites.
  - The extra scan cost falls under TM5 and C72.
- **Unchanged:** no new route to running corpus code, escaping confinement, or corrupting output. Boundaries B1–B6, the entry points and the scan flags are the same.

**Adopted:** the reviewer's optional check. T44 now also asserts that, for every mapped member, the new receiver set is a subset of `{T}` plus `Index.subclasses(T)`, so the change can only narrow. The two C3-fallback classes (`asyncio.streams.StreamReaderProtocol`, `importlib.machinery.AppleFrameworkLoader`) are recorded as a known limit in C75.
