# Red Team 4 — Express map, Gate 3

Returned by sf-red-team on 2026-10-22 against `03-program-design.md` (C44–C61). Recorded verbatim. F1–F6 resolved as C62–C67.

**Review kind:** red-team
**Verdict:** NEEDS REVISION (your scale: NEEDS REVISION, not FLAWED)
**Review:** independent
**Subject:** design `docs/plans/express-map/03-program-design.md`=081f0a1d…cbc5; `02-architecture.md`=570b5bce…da64; `01-product.md`=352960b0…2b40; `evidence/threat-model-2.md`=475541a0…5749
**Bottom line:** The architecture holds up and every fix below is local. One blocker: the `callback=` grammar can't be parsed by the existing detail parser and can't describe the real Express typings. Four more contracts can't be built as written: shared `#count` lines, the Express id rule, the C9 row list, and the overlay signature. Each can be fixed in the document before approval.

**Findings (most severe first)**
- **F1 BLOCKER:** the `callback=` grammar (C25, C61 (c), E12, E27) can't be implemented as written.
- **F2 MAJOR:** the existing `#count` categories are shared between the maps, so E5's byte-identical Node lines can fail (C49, least-confident 1).
- **F3 MAJOR:** the Express id rule makes `e.Request extends core.Request` a self-base, which validate refuses as a cycle (C28, E10).
- **F4 MAJOR:** C57's source for the 65 rows can't produce them, and the rows aren't single sites.
- **F5 MAJOR:** tracer step 5 and C51 have no owning operation or check, and E35 passes on a hard-coded 0.
- **F6 MAJOR:** several module contracts don't match the real code or the C53–C61 amendments.

## Findings

**F1 BLOCKER: the `callback=` grammar can't be implemented** (C13, C17, C25, C37; E12, E27)
- **It collides with the detail column.** Surface detail fields are split on `;` (`build/lang/javascript.py:92`), and an unknown key raises a ValueError. `callback=1+:2=…;3=…;4=…` puts a `;` between arities, so `parse_detail` throws on the Express surface. It is called by `recall.forms_for` (`tools/recall.py:61`), `Index` and `check_entries` (`javascript.py:1615`).
- **It can't hold one row per method.** A repeated key is refused (`:94`), and the grammar has one first index. But `use: IRouterHandler<this> & IRouterMatcher<this>` (express-serve-static-core 5.1.3 `index.d.ts:299`, `:1051-1054`, `:1234`) takes handlers from index 0 and from index 1.
- **It can't name some parameter types.** `RequestParamHandler` has 5 parameters, ending `value: any, name: string` (`:1049`, used by `param` at `:257`, `:1127`). E27 refuses arity outside 2–4, and the surface run refuses a type id that is in neither surface. `ErrorRequestHandler`'s `err: any` (`:70-81`) is why E12 writes `4=…`.
- **Consequence:** the surface build exits 3, or `app.use`, `router.use` and `app.param` get no row. Then `no-callback-row` is not 0 (C37), and middleware `req` reads, a C8 source, drop out of the claimed shapes.
- **Fix:** separate runs and arities with characters that aren't `;` (e.g. `callback=0+:2=…/3=…|1+:2=…`), and allow `-` for a parameter with no surface type. Allow arity 5 for `param`. Register `callback` in `parse_detail`'s VALUES. Add E12 rows for `use` (0+ and 1+), `param` (1:5) and the exact 4-arity row.

**F2 MAJOR: shared `#count` categories move the Node TOTAL line** (C19, C24, C49, E5)
- The Node TOTAL line prints every `COUNTED_JS` category, counted over the whole TSV (`recall.py:226-228`, `:265`). On verdaccio that is `not-in-surface=80 … declare-global=4 … fact-name-skipped=0` (`docs/plans/js-map/evidence/slice-21.md:82`).
- Express-pinned processing increments these same categories:
  - a declaration the id rule can't name gives `not-in-surface` (`jsmap.js:899`), e.g. `req.params.id` on the `ParamsDictionary` index signature, which is in core, not closure-only;
  - a refused name on an Express site gives `fact-name-skipped` (`:1098-1101`);
  - a subscription with no event name gives `event-generic` (`:981`).
- C49 only keeps the two new categories off the Node line, so E5 can fail and the design has no remedy.
- **Fix:** every count caused by an Express-pinned declaration or an Express site goes to an `express-*` category. Add an E-row: a fixture with `req.params.id` and `app.on(x, …)` gives no `not-in-surface` and no `event-generic` line.

**F3 MAJOR: the Express id rule is undefined where the two packages overlap** (C16, C28, E4, E10, C19)
- `@types/express` declares `interface Request extends core.Request {}`. It does the same for `Application`, `Express`, `Router` and `RequestParamHandler` (`.js-deps/verdaccio/node_modules/@types/express/index.d.ts:80, 90, 99, 113, 118`).
- Both packages produce `express.<Name>` ids (E4: `express.Request.body`, declared in core). So `express.Request` gets `bases=express.Request`, which validate refuses as a cycle.
- C28's merge rule covers an interface plus a value only, and E10 tests only `Router`.
- core's `declare global { namespace Express { interface Request … } }` (`core index.d.ts:6-15`), which `core.Request` extends, has no id.
- **Fix:** state the rule: an empty `e.X extends core.X` folds into core's row, and the global `Express.*` interfaces fold in or become a count. Add E10 cases for `Request`, `Application`, `Express` and `RequestHandler` with no self-base.

**F4 MAJOR: C57's 65-row list can't be extracted as written** (C9, C57, E34)
- recall prints at most 3 misses per entry (`recall.py:353`, `:378-384`), and slice 25 committed no per-site rows. The "slice-25 recall output" can't yield `url` 20 or `end` 9.
- The 65 are 52 (id, line) pairs. `headers` and `event:data` each carry two labels (`slice-25.md:70`; `probe-1.md:158`).
- So "exactly 65 rows, each matching a Node-map site" would hold duplicates, unless each row is keyed by (id, role, facet, file, line).
- **Fix:** derive the rows the way probe-1 Part C did, from the TSV's `#framework` lines of the six ids, expanded by label. Check the per-id counts (20 / 12+12 / 4 / 1+1 / 9 / 6), and say in C19 that credit is one-to-one per label row.

**F5 MAJOR: tracer step 5 has no owner, and E35 passes on broken code** (C27 (5), C32, C33, C38, C39, C51)
- No operation or E-row produces the pre-classification report: claimed-shape share, the probe map's map-alone score, the cause of each of the 8 lines, and the Express overlay count.
- recall's claimed line needs a map, and `feasibility-js.py` refuses 5-column site lines (`docs/plans/js-map/evidence/feasibility-js.py:241`).
- E35 asserts `no-callback-row 0` with no fixture where the count is non-zero, so a recall that prints a constant passes.
- C51's per-origin `source-sink` counts have no owner (`compose.py` is not in Files) and no row.
- **Fix:** name the step-5 operation (e.g. recall over a committed probe map), with an E-row. Add an E35 case where an inline-route site whose callable has no row gives `no-callback-row 1`. Give C51 an owner and a check.

**F6 MAJOR: contracts that don't match the code or the adopted C-rows**
- **Overlay signature.** The design gives `build(tsv, entries, surface, base=None)`. The real signature is `build(tsv, root, surface_path, entries="surface", built_ins=frozenset())` (`build/overlay_javascript.py:190`), and the feasibility tool calls it with 5 positional arguments (`feasibility-js.py:459`). E39's 3-argument call matches neither, so it passes on broken code. Fix: make `base` keyword-only and test the real 5-argument call.
- **Parent labels.** `check_entries` looks for a parent entry only in the map's own entries (`javascript.py:1597-1620`). Express inherited rows' parents are in `maps/javascript.yaml`, so validate (E26) and recall's "equal labels" credit both need the Node map loaded, which the design doesn't say. E11 also puts `bases=` on a member row. The current format has it on the class row only (`coverage/javascript-api-surface.txt:8125-8126`).
- **Module contracts not updated after C53–C61:**
  - the surface_express Rejects line (`03:74`) still compares the supplement with itself;
  - the cross-check contract (`03:125`) still says `git show` and `yaml.safe_load`, which C60 replaced;
  - the jsdeps and corpus contracts omit C59 and C54.
- **Smaller code mismatches:**
  - `parseArgs` refuses a repeated `--surface` (`jsmap.js:111`), and `--tool` is required (`:229-230`) but missing from the declaration;
  - the Express surface headers need `# package` lines under `# split: module` (`build/common.py:83-101`);
  - `surface_binding` requires a `# node-runtime:` header (`recall.py:144-156`).
- **C54's exit codes.** `corpus.py express` exits non-zero both when a corpus has no field and when the major disagrees with the lock. The Makefile can't tell the two apart, so a mismatch drops to the Node-only path. Fix: give them distinct exits, and stop the run on a mismatch.

## Lenses with no finding
- **Dependencies:** verdaccio's lock regeneration is safe. I ran `make-lock.py pnpm corpus/verdaccio/pnpm-lock.yaml --scope 'packages/*'` into scratch; the output is byte-identical to the committed `verdaccio.lock`. That file is unchanged since js-map slice 3 (`12a76d6`) and holds exactly the 9 closure lines. Least-confident 4 is settled as low risk.
- **Risk order:** the tracer order in C27 fails cheaply.
  - Least-confident 5 (growthbook's time and heap) is measured at tracer step 4, before classification.
  - Least-confident 3 (typed metavariables): probe-1 already matched arrows and nested closures, and an arrow passed as a call argument is the same shape.
  - Least-confident 2 is part of F1.
  - Least-confident 1 needs the F2 design fix, not a probe.
- **Sizing:** not applicable to a Gate 3 design.
- **Foundations:** the problems are F1 and F3; nothing else is introduced after its consumers.
- **Shape column consumers:** the overlay builder reads only `#fact` and `#file` lines, so it is unaffected. recall is changed by design.
- **Verifiability, coverage, hard bar and security:** the gaps are in F1, F4, F5 and F6. Every other Gate 2 row from C23 to C43 has an owning operation and a check (C38 and C51 are the exceptions, covered in F5).

**Threat model:** MODELED (supplied: threat-model-2, TEX9–TEX16). Its mitigations are adopted as C53–C61, but the module contracts still state the old forms (F6).

**Limitations:**
- SMTC was reported unhealthy, so all evidence is native file reads and grep (Manual tier), plus one execution: the lock probe.
- The Express typings were read from verdaccio's deps copy, 5.1.3 only. The 4.x typings are not installed, so F1 and F3 for 4.x are inferred.
- I did not run the oracle or any make target.

**SMTC receipt:** no leg was run. The packet reported SMTC as unhealthy, so the native fallback was used throughout, with the reduced evidence noted above.
