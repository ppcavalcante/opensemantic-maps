## What problem do we have?

Express's request, response, routers and handlers are outside the Node surface.
On verdaccio the map alone misses 99 of the 497 Node uses, and 65 of those misses
are Express handlers' `req` and `res` (01-product.md, js-map slice-25.md). Gates 1
and 2 approved the plan: an Express map of its own, `maps/javascript-ext-express.yaml`,
over the 4.x + 5.x surface with the Node surface as its base. It is measured on
verdaccio (Express 5), growthbook (Express 4) and the 65 C9 rows with C29's two 90%
bars. Gate 3 sets the function contracts, tests and security for that plan, and the
Node map's numbers must not move.

## How will we solve it?

Module contracts as the document declares them, one purpose each:

```text
tools/oracle/javascript/jsmap.js        # one ground truth for both maps (C6)
  EXPRESS_SETS = {4: {...}, 5: {...}}   # per major: closure alias dirs, exact versions (C34, C40)
  EXPRESS_MODULES                       # fixed module table; never path text (C15, C16)
  oracle ... --surface S [--surface S2] [--express {4|5}]
                                        # Node + Express ids; shape=<tag> per Express site;
                                        # #typings express<N>; express-* #count; exit 4 set mismatch
  surface --express {4|5} --base <Node surface>
                                        # express.<Name>[.<member>], inherited rows, callback= (C62)
build/surface_express.py (new)          # merge 4.x + 5.x runs + supplement; exit 3 on conflict (C46, C53)
build/common.py
  vkey("express4") -> ("express", 4)
  parse_callback(text) -> list[Run]     # full-match C62 grammar, arities 2-5, else ValueError
  format_callback(runs) -> str          # inverse (round trip)
schema/map.schema.json                  # JavaScript as_of ^(node|express)[0-9]+$
build/lang/javascript.py
  VALUES += callback; BASE_SURFACE = "coverage/javascript-api-surface.txt"
  Index(surface, base=None)             # both surfaces for bases=, subtypes, receivers, callback rows
                                        # Express ids only: handler-parameter, typed, chain, optional-chain,
                                        # module and maker forms; Node rules unchanged
build/generate.py                       # rule_id(lang, lab, api, stem=None) (C45)
build/validate.py                       # bases= exist, no cycle, labels = Node parent's or differs:;
                                        # callback rows; the two surfaces share no id
build/coverage.py                       # coverage/javascript-ext-express-coverage.json
tools/recall.py                         # sites N, inherited K, other-map M, outside 0 (exit 3);
                                        # one-to-one cross-map credit; --c9 FILE; claimed map-alone F/C
build/overlay_javascript.py
  build(tsv, root, surface_path, entries="surface", built_ins=frozenset(), *, base=None)
tools/jsdeps.py, deps/make-lock.py      # PINNED_CLOSURE dropped + printed; TOOL_NAMES += aliases (C59)
tools/corpus.py                         # express_major(name) -> int | None; express NAME: exit 0/1/3
Makefile                                # surface-express, feasibility-express, per-map corpus lists
tools/compose.py                        # source-sink --by-origin: by-origin <bucket> <n>, total
docs/plans/express-map/evidence/crosscheck-express.py  # pinned git blobs; binds by arity
```

The decisions to approve:
- **C44** pins growthbook at `ddd1141a419f56441ea754c5aa42795e81080291`, scoped to
  `packages/back-end/src` without `src/enterprise`, major `express4`.
- **C45, C69** give a JS map whose stem is not `javascript` its stem in every rule id
  (`poi-javascript-ext-express-…`, `overlay-poi-javascript-ext-express-…`). Node, Go,
  Python and Java ids do not change.
- **C46, C47** add a sibling surface script and a copy of the cross-check, so
  `surface_javascript.py`, the js-map tool and their tests (T19, T20, T71, T51) do not change.
- **C48** gives the closure list one owner (`jsdeps.PINNED_CLOSURE`). verdaccio's lock
  is regenerated without its 9 closure lines, each recorded `dropped (C14)`, and re-reviewed.
- **C49, C63** keep the Node TOTAL and framework lines byte-identical to js-map slice 25:
  - the other map's `#literal` lines count as other-map;
  - every Express count goes to an `express-*` category on the Express line only;
  - `#typings` is keyed per typing set.
- **C50, C58** give each map its own corpus list. An empty list prints
  `javascript-ext-express skipped (empty corpus list)`, and the completion witness refuses that line.
- **C51, C66**: `source-sink` is expected to grow, and every new function is read by hand.
  `--by-origin` counts the functions per map. Step 5 of the tracer is
  `make feasibility-express`, which runs over `evidence/probe-map.yaml`.
- **C62** fixes the `callback=` grammar: runs joined by `|`, each
  `<first-index>[+]:<arity>=<type>,…[/…]`, with arities 2–5 and `-` for a parameter
  with no surface type. `use` takes two runs; `param` takes `1:5`.
- **C64** folds `e.X extends core.X {}` into core's row, and a global `Express.*` interface
  into the row that extends it.
- **C65** takes the 65 rows from slice 25's verdaccio TSV `#framework` lines. The counts
  must be `url` 20, `headers` 12+12, `method` 4, `event:data` 1+1, `end` 9 and `setHeader` 6,
  committed as `evidence/c9-rows.tsv`. Credit is one-to-one per label row.
- **C67** aligns the contracts with the code: a keyword-only `base`, the Node map loaded
  for parent labels, a repeatable `--surface`, and `corpus.py express` exits 0, 1 or 3.
- **C68** leaves `Corpus` unchanged, so the major comes from `corpus.express_major`.
- **C52** records Gate 2 QA N3 (`@types/connect` 3.4.38 serves both sets) and N4.

## How will we confirm it is solved?

The test plan has 59 rows, E1–E49 with sub-rows. All are examples except five
properties: E14, E24, E27, E30 and E35, each checked by exhaustive iteration under
`unittest`. All are planned, and none has run yet.

| Behavior | Test | Guards |
|---|---|---|
| both majors resolve with exact file sets; a mismatch exits 4 | E1, E2 | core, security |
| Node ids kept; Node lines byte-identical; Express counts off Node categories | E3, E5, E5b | core, boundary |
| Express ids for Express members; Express owners in `#fact` | E4, E8 | core |
| augmentation (root or deps) counted, never a site | E6 | security |
| one shape tag per site, claimed wins | E7 | core, security |
| growthbook under the limits; root files only; paths-file keys | E9, E9b, E9c | performance, security |
| surface ids, overlap fold, inherited and callback rows | E10, E11, E12 | core |
| surface and supplement refusals; headers; `NODE_OPTIONS` refused | E13, E15, E15b, E15c | error, security |
| merge across majors; rebuild byte-identical | E14 | core |
| `vkey` and schema `as_of` | E16 | boundary |
| handler, typed, chain, module/maker and optional-chain forms; none on an unclaimed receiver | E17–E22 | core, boundary |
| Node rules unchanged; stem ids, no collision, no typings text | E23, E24, E25 | core, security |
| validate: bases, parent labels, callback round trip, disjoint surfaces | E26, E26b, E27, E28 | error, security |
| coverage over Express ids only | E29 | core |
| per-map counts add up; 0 sites fatal; loud skip | E30, E31, E32 | error, security |
| one-to-one credit; C9 extraction and refusals | E33, E34a, E34 | core, security |
| claimed line, `no-callback-row`, tag counts sum | E35 | core, security |
| typings per set; the other map's `#literal`/`#count` | E36, E37 | error |
| overlay base, stem ids, positional signature | E38, E38b, E39 | core |
| closure and alias names refused, closure dropped, corpus major exits | E40, E41, E42, E42b, E42c | security, error |
| Go scan excludes Express rules; per-map lists; oracle args; step 5 | E43, E44, E45, E48 | core, boundary |
| cross-check reads pinned blobs and binds by arity | E46, E47 | security |
| `source-sink --by-origin` buckets sum to the total | E49 | core |

- **Security.** threat-model-2 is MODELED, and TEX9–TEX16 are adopted as C53–C61:
  - the supplement hash is pinned and its ids are checked;
  - the major is checked against the reviewed lock;
  - augmentation from any non-pinned origin is counted;
  - each site gets one tag;
  - the C9 file is pinned;
  - an empty list prints a loud skip;
  - aliases are refused;
  - git reads are hardened and YAML goes through `NoAliasLoader`;
  - the paths keys, the E41 reference, the shared parser and the launcher are covered (C61).

  No new path runs corpus or package code, and the jail checks stay T11a and T15a.
- **Performance.** growthbook's oracle heap and time are measured under the existing limits at the tracer (E9).
- **DRY.** One `parse_callback` serves validate, `javascript.py` and recall. One
  `PINNED_CLOSURE` serves `jsdeps.py` and `make-lock.py`. The Express forms are keyed
  to Express ids, and the sibling script and the copied cross-check leave the Node tools alone.

The least confident decisions, and what settles each:
1. Whether the C34 walks keep verdaccio's Node lines byte-identical, including
   `not-in-surface=80` (E5 at the tracer).
2. Whether the `inline-route` tag and the C62 grammar hold for `use`'s two runs and
   `param`'s 5 parameters (E7, E12).
3. Whether typed metavariables match generic and intersection annotations inside
   route-call literals (E17, E19).
4. The verdaccio lock regeneration (C48), settled as low risk: red-team-4 reproduced the
   committed lock byte for byte, and E41 keeps it that way.
5. growthbook's time and heap at 284k LOC (E9).

Recommendation: approve. Every review finding is adopted as a C-row, and the four open risks are each decided by a tracer test before any classification starts.
Limits: SMTC was unhealthy, so all evidence is Manual tier. No make target, oracle or test was run. The 4.x typings were not installed, so F1 and F3 are inferred for 4.x. Several threat-model-2 items are not yet verified and are checked at the tracer: the submodule layout, the alias names, growthbook's `@types` dependencies and its pnpm protocols. QA N1 is open and non-blocking: `build/overlay.py` is a `rule_id` caller with unchanged behaviour but is not listed in Files.
Gate 3 QA: READY at round 5, after the user approved two reviews past the round limit. Blocking findings: none. Before QA, threat-model-2 came back MODELED (adopted as C53–C61) and red-team-4 came back NEEDS REVISION (F1–F6, adopted as C62–C67). Gates 1 and 2 were approved on 2026-10-22. READY does not mean approved.
Sources: 03-program-design.md (C44–C69, Files, Modules and interfaces, Test plan, Invariants, Threat model, Least confident); gate-3-qa.md; evidence/threat-model-2.md; evidence/red-team-4.md; evidence/impact-1.md, impact-2.md, impact-3.md; evidence/repo-view-*.md; 01-product.md; 02-architecture.md.
Approve Gate 3, or what should change?
