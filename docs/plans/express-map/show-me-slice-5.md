# Slice 5: growthbook pinned and locked; oracle measured on the resolved program (C89, C90); its own scan limit (C91); both maps report on it

## Delivered

growthbook (`ddd1141a419f56441ea754c5aa42795e81080291`, `packages/back-end/src/` without `src/enterprise/`, `express: 4`) is pinned, and its lock is reviewed. Both maps now report on it.

```diff
  corpus.yaml                                 + growthbook (C44)
+ tools/oracle/javascript/deps/growthbook.lock     904 packages, 0 closure names; express 4.21.2
+ tools/oracle/javascript/paths/growthbook.json    3 workspace entries; prefix keys back-end/* -> packages/back-end/*, shared/* -> packages/shared/*
  tools/oracle/javascript/deps/make-lock.py   pnpm: a root snapshot `link:` goes through the importer table; `cpu` builds dropped (39)
  tools/oracle/javascript/jsmap.js            paths-file `<name>/*` keys; prefixed(): .ts .tsx .d.ts .js .jsx .mjs .cjs, then index
  Makefile                                    growthbook in both lists; SCAN_SECONDS_growthbook ?= 3600; scan_limit()
  tests/tools/test_{corpus,jsmap,jsdeps,regress_javascript}.py   E42, E9b, E9d, E44b; T72 and T34 subtests
```

No signatures changed. `readPaths` returns `{ files, dirs }`, and bare keys are unchanged. **The oracle first saw only part of the program.** growthbook imports its own files as `back-end/*` and `shared/*`, so the first run left 7,486 `#unresolved` lines in 1,088 of 1,145 files and found 24 `express.Request.body` sites. C89 and C90 fixed this: the oracle now has 0 `back-end/` or `shared/` unresolved lines, and 986 `.body` sites.

## Proof

Witness: `scan-results/express-map/witness-5.log`, `witness-exit=0 seconds=6320`.

| promise | observed |
|---|---|
| pinned, locked | verified at `ddd1141`; `corpus.py express growthbook` -> 4; `make js-deps` exit 0; 0 closure names |
| oracle heap and time (Least confident 5) | 12.96 s / 3.37 GB max RSS (witness); 14.53 s / 3.42 GB (Engineering); 0 `src/enterprise` sites |
| scan cost (C91) | growthbook 1,420.0 s (witness) and 1,487.6 s, under its own 3,600 s limit. Of 1,924.91 s, the maps' rules took 1,895.37 s and the overlays 102.15 s. Peak 19,080,380,416 bytes RSS |
| Express map, growthbook | +overlay 2813/2834 99.3%; claimed map-alone 673/675 99.7%; total map-alone 673/2834 23.7% |
| Express map, verdaccio | unchanged: 147/212, 206/212, claimed 147/149; c9 overlay 61/65, claimed-map 19/21 |
| Node map, growthbook | map 1319/2179 60.5%; +overlay 1399/2179 64.2%. Reported, not compared (C26) |
| tests, regress diff, reads | `make js-test` OK both runs with E9b E9d E42 E44b; diff empty; 44 needed, 0 missing |

The 23.7% comes from 2,138 `alias` (976) and `wrapper` (1,162) sites that the seed rules do not claim. Most are the REST handlers' `ApiRequest<…>` and the controllers' `AuthRequest<…>`. Slice 6's feasibility check judges this gap.

**Read findings in growthbook (worth a look, none confirmed exploitable):**
- Four findings, in `findOrCreateGeneratedHypothesis` (`GeneratedHypothesis.ts`), the Vercel controller (`vercel-native-integration.controller.ts`) and `getExperimentsFrequencyMonth` (`experiments.ts`), are withheld pending disclosure.
- `getExperimentsScript`: the public JS endpoint is built from stored visual experiments, by design.

## Limits

- The growthbook scan peaks at 19 GB RSS. `--mem-mb 8192` is not enforced on macOS, so on Linux the scan would not fit.
- Scan wall time follows machine load: 975.5 s, 1,924.91 s, over 1,800 s and 1,487.6 s on the same rules. A busier machine could still exceed 3,600 s.
- 9 `#unresolved` remain, none on Express's path. Engine warnings: `Mixpanel.ts` partially parsed, `AnalyticsExplorationModel.ts` not scanned. 1,063 `req.body` texts against 986 sites, a gap not measured.
- 8 MINORs carried. Code review:
  - (1) `prefixed()` is not TypeScript's resolution in full.
  - (2) An escape from `--root` counts as `#unresolved`, not `refused-path`.
  - (3) E9d's surviving mutants M1–M4, M7 and M8. QA says to fix them in a later tool slice.
  - (4) E44b does not cover `-` -> `_`.
  - (5) E9b's TSV half skips silently.

  Security:
  - (6) The same issue as (2).
  - (7) The `cpu` drop runs before the name checks.
  - (8) The environment's `SCAN_SECONDS_*` values are spliced into the recipe.

## Next

Slice 6 brings the feasibility report. For each corpus it gives the claimed-shape share, the probe map's claimed map-alone score and the +overlay score. On the 65 rows it gives the overlay count and each remaining line with its shape. You then decide GO or STOP (C71). A STOP replans before classifying.

## Recommendation

Continue. Every witness step passed, and the reviews returned code-review SHIP, security PASS and QA VERIFIED. The total map-alone gap is exactly the question slice 6 is built to judge. Re-steer if you want the 19 GB peak, the scan's sensitivity to load, or MINOR (3) dealt with before classification.

Status: slice 5 complete at commit bf14545 on branch express-map.
Sources: evidence/slice-5.md, 04-slices.md (C89–C91, rows 5–6, Slice 6 interfaces), 00-status.md, scan-results/express-map/witness-5.log
Continue to slice 6, or re-steer?
