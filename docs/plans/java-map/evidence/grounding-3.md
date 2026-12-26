# Gate 3 grounding (2026-09-29)

Read-only dispatches, all Manual tier (SMTC's structural core fails in this repository). Each section is a subagent's result, saved verbatim by the main agent.


---

## sf-repo-view: build layer

**Verdict: FAILED.** SMTC's required first step failed, so I read the files directly as you instructed; the evidence below is manual tier, but every file and question in scope is answered with citations.

**Summary:** Java needs changes in three places in `build/common.py` (a `vkey` format, a `NAME_KINDS` key, and the order the surface header writes its lines) and a real third branch in the schema. `generate.py` and `coverage.py` have nothing Go- or Python-specific that blocks Java. `validate.py` never reads `bases=` today, and the C27(2) "reason" has no field in the schema to live in.

---

### build/common.py
Top-level declarations:
- `ROOT` L5: the repository root.
- `class Sym` L8-24: `__init__(sid, kind, since, deprecated, detail, packages=None)` L13, which turns `-` into `None` for `deprecated` and sets `pkg`/`name` through `split_api`. Properties `owner` L18 (the name up to its last `.`) and `member` L22 (the last segment).
- `PKG_NAMES` L27: package path to package name, filled only by Go surfaces.
- `NAME_KINDS` L30: `{"go": ("method","imethod","field"), "python": ("method","attribute","property")}`.
- `split_api(api, packages=None)` L33-53: with `packages`, the id is split at the longest declared module followed by `.` (L41-46), or it raises `ValueError`. Without `packages` it uses Go's "first `.` followed by an uppercase letter" rule.
- `vkey(v)` L56-65: accepts `go1.N`, `vX.Y.Z` and `mypyX.Y.Z` only; anything else raises "bad version".
- `load_roles()` L68.
- `load_surface(path)` L72-97: `# split: module` (L78) switches to module mode. After that, each `# package <pkg> <name>` line (L80-87) must come before any item. Each item line is split into exactly 5 tab-separated fields (L90).
- `surface_header(path)` L100-114: reads only the leading comment block and returns `('module', frozenset)` or `('go', None)`.
- `load_map` L117, `labels_of(entry)` L121-125.
- `pkg_of_pattern(pat, packages=None)` L128-141: in module mode a glob must start with a declared module plus `.`, and it can never span modules.
- `glob_covers(pat, sym, packages)` L144-149: an fnmatch match that must also be in the symbol's own module.
- `excluded_by(sym, exclusions, packages=None)` L152-168: an exact match always covers. A glob covers a symbol only if `vkey(since) <= vkey(as_of)` (the `as_of` rule), and raises if the two use different version formats (L163-165).
- `name_groups(doc, surface)` L171-183: indexes `NAME_KINDS[doc["lang"]]` (L180).

**Question: where does `lang: java` with `# split: module` and `jdk27` versions need changes?**
1. **`vkey` L60-61** needs a `jdk(\d+)$` format. Without it, `excluded_by` L162 raises for every Java glob exclusion, so `validate`, `coverage` and `fmt_map` all fail. The design still has to decide what goes in the `since` column: the surface version, as Python does with `mypy2.3.1` (`surface_python.py:50,337`), or the first release (C10's first/last could instead live in `detail`). The `as_of` rule compares that column.
2. **`NAME_KINDS` L30** needs a `"java"` key. Today it only raises `KeyError` when a Java entry uses `via: import`, because of the short-circuit at L180.
3. **Needs no code change**, provided the Java surface writes its header in the order `surface_python.py:330-335` does: `# split: module`, then `# package <pkg> <pkg>` with 4 tokens (L81). Under that condition these already handle Java:
   - `split_api` in module mode: `org.omg.CORBA.ORB` becomes (`org.omg.CORBA`, `ORB`), and `java.util.Map.Entry.getKey` becomes (`java.util`, `Map.Entry.getKey`).
   - `load_surface`, `surface_header`, `pkg_of_pattern`, `glob_covers`.
   - Two cautions: any fingerprint header line (C20) must not start with `# package `, and a `# package` line after items raises (L84-85).
4. **Things to note, no change needed:**
   - For a nested type such as `java.util.Map.Entry`, `Sym.owner` is `Map` and `Sym.member` is `Entry` (L18-24). `lang/java.py` has to tell type kinds from member kinds, as `python.py:75` `owner_id` does.
   - A package whose name equals a type-qualified name would be split wrongly without any error, because `split_api` takes the longest prefix. The surface builder could assert this never happens.

### schema/map.schema.json
- The `lang` enum is at L14-20 (`go`, `python`).
- There is a single `if` (L38-44, `lang == python`) / `then` (L45-79) / `else` (L80-113). The `else` branch applies to every language that is not Python.
  - Python branch: api pattern L51 `^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$`; `as_of` L60 `^mypy\d+\.\d+\.\d+$`; kinds L64-72 `function, class, variable, alias, method, attribute, property`.
  - Go (`else`) branch: api pattern L86 `…\.[A-Z][A-Za-z0-9_]*(\.[A-Z]…)?$`; `as_of` L95 `^(go1(\.\d+)?|v\d+\.\d+\.\d+\S*)$`; kinds L99-106 `func, method, field, type, imethod, var`.
- `$defs/entry` L154-266 has `additionalProperties: false` (L156). Its allowed keys are `api, role, facet, args, returns, roles, tricky, via, match, note, refs`, and `via` is limited to `typed/var/ctor/import` (L194-199).
- `$defs/exclusion` L267-298 requires `match`, `reason` (at least 10 characters) and `as_of`.

**Question: what must a `java` branch contain?**
- Adding `java` to the enum alone would drop it into the Go `else` branch. That branch rejects `java.lang.Runtime.exec` (lowercase member) and `java.util.Map.Entry.getKey` (more than two segments after the package).
- The fix is to restructure into `allOf: [{if python, then …}, {if java, then …}, {if go, then …}]`, or a nested `else: {if java …}`.
- The Java `then` needs:
  - An api pattern like Python's: `^[A-Za-z_$][A-Za-z0-9_$]*(\.[A-Za-z_$][A-Za-z0-9_$]*)+$`. This accepts all three examples, including uppercase package segments like `CORBA`. Package membership is left to `validate.py:44`'s surface check.
  - An `as_of` pattern that exactly matches the new `vkey` regex, e.g. `^jdk\d+$`.
  - A kinds enum equal to the kinds the surface program writes. That list is not decided. Probe-1 L17-19 names class, interface, enum, record, annotation, method, field and enum constant, and notes that constructors are not listed.
- C27(2)'s "stated reason" has no field: `entry` has no `reason` key, so the design must either reuse `note` or add a property.

### build/generate.py
Declarations:
- `HEADER` L21: `# GENERATED from {map} by build/generate.py — do not edit`, written at the top of each rule file.
- `_Dumper` L24-28 (no YAML aliases) and `_str` L31.
- `rule_id(lang, lab, api)` L39-40: `poi-{lang}-{role}-{facet}--{api with / → _ and . → -}`.
- `build(map_path, out_root)` L43-155.
- `check(maps)` L158-180: regenerates into a temp tree and diffs it against `rules/<stem>` and `tests/<stem>/generated`.
- `main()` L183-192: refuses to run with no maps.

`lg.<name>` attributes used, with line: `BASE_SURFACE` L51-52, `Index` L53, `VIA` L63, `matching` L67, `by_name` L102, `imports_for` L111, `qualifier` L112, `synth` L124, `name_hits` L129, `WRITE_ROLES` L130, `render` L142, `EXT` L141 and L147. Elsewhere, `validate.py` uses `VIA_ENUM` (L47) and `overlay.py` uses `WRITE_ROLES`, `VIA` and `not_assigned` (L116, L121, L124). Python's `Index.module_quals`/`owners_of` are used only by `go.py` (L246, 250, 441, 454) and are not needed by the shared layer.

How it works:
- **Naming:** rule files are `rules/<map stem>/poi-<role>.yaml` (L87-94); fixtures are `tests/<stem>/generated/poi-<role>/NN.<EXT>` (L138-142).
- **Packing:** pass 1 (L106-121) packs items into fixture files so that no two packages sharing a `qualifier` meet in one file. Pass 2 (L123-137) runs `synth`, then `name_hits`; a decoy line matched by a name-scoped entry is turned into a positive (L131-134).
- **Tricky entries:** entries with `tricky: true` get no synthesized fixture (L84-85). Each such rule id must appear in the hand-written `tests/<stem>/poi-<role>.<EXT>`, or generation exits (L144-152).
- **Rule metadata:** L68-78 (`pkg`, `symbol_kind`, `since`, `deprecated`); `languages: [lang]` is at L81.

**Question: anything Go- or Python-specific left?**
- Nothing blocks Java.
- Harmless leftovers:
  - The `/`→`_` replace in `rule_id` L40.
  - The comment at L49-50 ("Go: the stdlib").
  - The comment-prefix difference: `render` writes the fixture's first line itself, so `java.py` must emit `// ruleid:`/`// ok:` instead of `#` (`python.py:584,589,601`).
- Qualifier packing fits Java if `java.qualifier` returns the simple type name: two same-named types (e.g. `java.util.List` and `java.awt.List`) cannot both be single-type-imported in one file.
- `NN.java` file names are not valid Java class names. Whether the engine cares is unmeasured.
- `name_groups` (L56) relies on `NAME_KINDS` (see common.py above).

### build/validate.py
- `SCHEMA` L14.
- `validate(path)` L17-78 runs these checks:
  1. YAML parses (L19-22).
  2. JSON-schema errors, each tagged with its api (L23-31), and it stops there if any are found.
  3. For each entry (L38-61): duplicate api (L41-43), api in the surface (L44-45), `via` in `lg.VIA_ENUM` (L46-48), `match` requires `tricky` (L49-50), role is known (L54-55), facet belongs to the role (L56-58), no role/facet pair twice (L59-61).
  4. For each exclusion (L63-77): a glob spanning modules raises and is reported (L67-73), the exclusion matches at least one symbol (L74-75), and no symbol is both mapped and excluded exactly (L76-77).
- `main()` L81-92: refuses empty input.

**Where C27(2) could go:** after the entries loop (L61) and before the exclusions (L63). The cleanest form is an optional language hook, e.g. `if hasattr(lg, "check_overrides"): errs += lg.check_overrides(doc, surface)`, which leaves Go and Python unchanged.

**Where `bases=` would be read:** `validate.py` never reads `Sym.detail` today. `bases=` is parsed only in `lang/python.py` (`_fields` L58-61, `Index.__init__` L91-92, `mro` L141, `_depth_first` L164). So C27(2) has to build `lg.Index(surface)` inside `validate`, or in the hook, to find each entry's nearest overridden parent and compare its `labels_of`.

### build/coverage.py
- `dispositions(doc, surface)` L21-32: each symbol is mapped if its id is an entry api, otherwise excluded if `excluded_by(sym, exclusions, packages)` finds a cover (with `packages` from `surface_header`, L24), otherwise unreviewed.
- `report` L35-78: rolls up per kind and per `sym.pkg`, with status done/partial/untouched (L57).
- `main` L81-108: `--list`, `--pkg`, `--check`; writes `coverage/<stem>-coverage.json`.
- There are no language branches. For Java it depends only on `vkey` (through `excluded_by`) and on `sym.pkg`, which is the Java package, not the module.

### build/lang/python.py (template for java.py)
Constants:
- `EXT="py"` L37, `BASE_SURFACE=None` L38.
- `VIA=("ctor","typed")` L40, `VIA_ENUM=("typed","ctor","import")` L41.
- `WRITE_ROLES=("config","sink")` L45.
- `MEMBER_KINDS` L47, `CALL_KINDS` L48, `BUILTINS` L49, `LITERAL_OWNERS` L50.

Helpers:
- `qualifier(pkg)` L53 returns the module itself.
- `_fields(detail)` L58 parses `k=a,b;…`.
- `_public` L64, `_met` L69 (import-prefix match), `owner_id` L75.

`class Index(surface)` L81-216:
- `__init__` L86-98 reads `bases=` into `children` (L91-92), `returns=` into `returners` (L93-94) and `type=` into `holders` (L95-96).
- `module_of` L100.
- `spelled` L103-117 reads `aliases=` (L114). `spellings` L119.
- `subclasses(t)` L122-131: the transitive public children.
- `mro(c)` L133-157: C3 over `bases=` in declaration order, falling back to `_depth_first` L159 and warning on stderr. `mro_fallbacks` L170-173.
- `receivers(t,m)` L175-183, `ctors(t,m)` L185-193, `typed_holders(t,m)` L195-202.
- `guards(t)` L204-207 builds import guards over `subclasses`, not `receivers`.
- `module_quals` L209 and `owners_of` L213 are unused by the shared layer.

Shapes:
- `_inside` L221, `_import_guard` L225, `_bare` L231, `_one` L240, `_spelled_branches` L244, `_short` L253, `_ctor_branches` L258-290, `_use` L293.
- `shapes(sym,labels,idx,via)` L299-325: functions and classes become calls; variables and aliases become bare names. A member gets branches for:
  - `ctor`;
  - `typed`, one `metavariable-type` per receiver;
  - typed holders;
  - the class object;
  - literal owners;
  - `import` with its guard.
- `_either` L328.
- `matching(...)` L332-342: one body per (entry, label), with the import guard kept outside `not_assigned`.
- `_read_guarded` L345.
- `not_assigned(sym,labels,main)` L349-360: excludes the assignment target, then restores reads on the right-hand side.

Fixtures:
- `_ctor_pick` L369, `_call_spelling` L383, `_receivers` L392.
- `imports_for(sym,idx)` L410-421.
- `_form_ok` L424, `_reached` L433, `_reach_hits` L457.
- `synth(sym,labels,idx,role_apis,n,via,file_imports)` L472-540: returns `(bodies, [])`.
- `by_name(items)` L543-556: `dotted` and `member` tuples.
- `name_hits(by,need,file_imports,body,line,idx,write)` L559-578: `need` and `body` are unused.
- `render(imports,items,rid_by_api)` L581-603.

`platforms=`, `added=` and `removed=` are never read.

**How Index expands a base-class entry, and the C11 skip:**
- `subclasses(t)` collects every public transitive child through `bases=`.
- `receivers(t,m)` keeps `t` plus each subclass `S` whose MRO reaches `t` with no earlier class `X` for which `f"{X}.{m}"` is a surface id (L179-182).
- That receiver set feeds the `typed` branches (L315-317), `ctors` (L189-190), `typed_holders` (L199) and the fixture side (L447).
- So the skip depends on whether the override is a **surface id**, not on whether the map has an entry for it. This matches python-surface-gaps C11's wording ("a new surface id that overrides…"; `02-architecture.md` L11) and its note that "the generator is not changed".
- Two consequences for Java:
  - If an override is excluded rather than mapped, the parent rule still skips that subtype's receivers. That is why C27(2) is needed.
  - C3 is Python's MRO. Java's class-then-interface resolution (C13: the nearest public supertype that has the member) needs its own `mro`/`receivers` rule. Run as-is on Java's diamond interface hierarchies, C3 is untested and may fall back to depth-first.

### build/surface_python.py (template for surface_java.py)
- `SINCE` L50, `CALLABLE_KINDS` L51, `log` L54, `read_versions` L58, `_private` L61, `stub_modules` L65, `build_items` L90.
- `VERSIONS` L101 (3.10–3.15), `DETAIL_VERSION` L102 (3.14), `KEEP_EXEMPT` L105 (empty; changing it needs the user's approval).
- `MergeError(reason, ids)` L108-113: reasons are `tie`, `two-survivors` and `chain`.
- `_fold` L124-146.
- `merge_versions(obs)` L149-229: folds aliased ids and computes `added=`/`removed=` from where the item is present (L219-225). Details come from `DETAIL_VERSION`, or else the newest version that has the item (L196). Platforms are unioned; the callable kind wins a kind conflict (L205); `bases`, `returns` and `type` are unioned (L206-218).
  - Java will hit kind conflicts: probe-1 L81 records `ByteOrder` going from class to enum and `StructuredTaskScope` from class to interface.
- `read_previous` L232-244: `--previous` gives id → `since`; a missing file counts as empty history. `read_ids` L247-250 reads `--keep`.
- `detail` L253-258, `owning_module` L261, `live` L266.
- `main` L272-344:
  - Exit 2 on a pin mismatch (L277-281).
  - `--keep` must list at least one id (L283-290).
  - Exit 1 on a blocking build error (L300-302), a `MergeError` (L311-315), no items (L316-318), a kept id that is now missing (L320-323), or an item outside every listed module (L325-328).
  - Header, L330-335: four lines (title, source, `typeshed-sha256`, `# split: module`), then the `# package m m` lines, then `# symbol\tkind\tsince\tdeprecated\tdetail`.
- **Output only on success:** stdout is written once, at L338, after every check has passed. The Makefile adds a second guard (`Makefile:85-86`, `> $(PY_SURFACE).new || { rm -f …; exit 1; }` then `mv`), because the redirect alone would truncate the file.

---
**Tier:** manual (direct file reads after SMTC failed).

**Limitations:**
- SMTC is broken in this session. `smtc context from-files` returned `analysis_failed` ("workspace source parse is incomplete"), so there is no structural (graph) evidence. Nothing about callers was proven; the "used by" statements come from grep.
- `build/fmt_map.py` (L31-42) also calls `split_api` and `pkg_of_pattern`. I checked it only briefly; it inherits the common.py behaviour described above.
- `build/lang/go.py` was listed only for comparison.
- The Java kind names and the meaning of `since` are not decided in any file I read.

**SMTC receipt:**
- `context from-files` — run. Argv: `smtc context from-files --root <root> --file <root>/build/common.py --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-codebase-orient-2026-09-29`. Result: outer `ok:false`, inner error `analysis_failed`. No fidelity or function count and no truncation or ref. The required core failed, and I did not route it to `sf-smtc-doctor` because you had already told me SMTC is broken this session.
- `inspect file`, `analyze architecture`, `inspect imports`, `deps reverse` — not run, because the core had failed.


---

## sf-repo-view: tools layer

# Java map Gate 3 briefing: declarations the design will change in the measurement tools

I read every file in scope in full, plus the helpers it depends on (`build/common.py`, `tools/_common.sh`, `tools/fetch-corpus.sh` and the matching `tests/tools/test_*.py`). No files were changed. The citations are `file:line` under `<repo>/`. The tier is Manual: no SMTC command was run.

**Verdict:** FAILED under the orientation card, because the card's required SMTC step was not run, as you instructed. The manual briefing below covers the whole requested scope, and every file is answered.

---

## 1. tools/recall.py (170 lines)

**Declarations**
- `:28-31` imports. It puts `build/` on the path and imports `labels_of, load_map, load_surface, name_groups` from `common` and `WRITE_ROLES` from `lang.python`. `WRITE_ROLES` is `("config","sink")`, defined at `build/lang/python.py:45`.
- `:35` `COUNTED = ("any","unchecked","not-in-surface","shadowed","removed-module","dunder","private-name","ambiguous","refused-path")`. It does two jobs: it is the only list of `#count` categories that are accepted, and it sets the order of the TOTAL suffix.
- `:39` `forms_for(sym, role) -> set[str]`. It chooses which oracle forms count as sites for a symbol. The branches are checked in order:
  - Go `func/method/imethod` → `{call}` (`:40-41`).
  - Python `function/class` → `{call}` (`:45-46`).
  - `variable/alias` → `{ref,call}`, plus `write` for a write role (`:47-48`).
  - `attribute/property` → `{ref}`, plus `write` for a write role (`:49-50`).
  - Go `var` → `{ref,call}` (`:51-52`).
  - Go `field` → `{write,key}` for config or sink, else `{ref}` (`:53-54`).
  - `detail` starting `struct` → `{lit}`; `detail` starting `func(` → `{decl}`; anything else → `{call}` (`:55-59`).
- `:62` `main()`. It takes no parameters and parses `sys.argv` by hand.

**Command line:** `recall.py MAP ORACLE_TSV POI_JSONL [--map-only] [--scan SCAN_JSON]`
- The three positional arguments are unpacked at `:63`. With fewer than three, Python raises an uncaught `ValueError` (exit 1).
- `--map-only` (`:64`) drops records whose `labels.origin == "overlay"` (`:115`).
- `--scan` (`:67`) keeps only the checked files that the scan's `paths.scanned` actually read. The rest go into `skipped` (`:102-107`).

**Exit codes**
- 0: success.
- 2: malformed oracle line (`:80-84`).
- 3: not-in-surface (`:96-99`).
- 1: any uncaught exception, for example a KeyError at `:127`.

**Oracle parsing (`:76-94`)**
- The TSV must have exactly 4 columns, and column 4 must be ASCII digits.
- `#call` and `#fact` lines are skipped (`:78`).
- Any other `#` tag is fatal, as is a `#count` whose category is not in `COUNTED` (`:81-82`). Both fail with exit 2.
- `#file` adds the file to `checked` (`:86-87`).
- `#count` increments `counted[form]` and sets `has_count` (`:88-90`).
- The not-in-surface check applies to Python only: `python = doc["lang"] == "python"` (`:74`). A site whose id is missing from the surface increments `counted["not-in-surface"]` (`:91-92`), and a non-zero count is fatal at `:96`.

**Points (`:109-118`)**
- A record is skipped if it is flagged `test` or its file is not in `checked`.
- Points are keyed `(api, role)` and hold `(file, line, end_line)`.

**Name groups (`:121`)**
- `alias = {(a, k[2]): set(g) ...}` is keyed by `(api, role)` only. The facet (`k[3]`) is dropped, so an api that sits in two groups with the same role would have one overwrite the other.
- `name_groups` (`build/common.py:171-183`) looks up `NAME_KINDS[doc["lang"]]` at `common.py:180`. `NAME_KINDS` (`common.py:30`) has only `go` and `python`, so **a Java map raises KeyError today**.

**Scoring (`:123-146`)**
- `values` (function values, reported apart) are computed only for kinds `func/method/function` (`:134-135`).
- Recall: a site is covered by any point of the alias group with the same role (`:136-137`).
- Over-match is judged against the whole group's sites, but only the api's own points are counted (`:139-141`).

**Every printed line**
- stdout `:148`: the header `f"{'api':44} {'role':10} {'oracle':>6} {'found':>6} {'recall':>7} {'extra':>6} {'fnval':>6}"`.
- stdout `:149-151`: one row per (entry, label), sorted by `(recall fraction, -sites)`, as `f"{api:44} {role:10} {n:6} {c:6} {rc:>7} {x:6} {v:6}"`. `rc` is `"  -"` when there are no sites.
- stdout `:154-158`: `\nTOTAL oracle sites {want}, found {covered} -> recall {r:.1f}%; points {points}, over-match {extra} -> precision {p:.1f}%; function values (invisible to patterns) {values}`. Two optional suffixes follow:
  - `; {unread} sites in {n} files the scan did not read`, only when files were skipped.
  - `; counted any=… … refused-path=…`, only when `has_count` is true. It is built at `:95` by iterating `COUNTED`.
- stdout `:159-166`: `\nmisses / over-matches (first 3 per entry):`, then `  {api} [{role}]`, `      miss  f:l` and `      extra f:l`.
- stderr: `error: {tsv}:{n}: malformed oracle line` (`:83`), or `error: {tsv}: {k} uses resolve to ids not in {surface}; counted …` (`:97`).

**What pins the current output**
- `tests/tools/test_recall.py:148-149` asserts the exact Go TOTAL with no suffix. The Go oracle writes no `#count` lines (a grep of `tools/oracle/go/*.go` found none).
- `test_recall.py:133-134` and `:156-158` assert the exact 9-category Python suffix in `COUNTED` order.
- The Makefile reads only `grep ^TOTAL` (`Makefile:148-149,179`).

**Question: where each Java change goes, keeping Go and Python byte-identical**
- **New `#count` categories:** do not append to `COUNTED`. Add a per-language tuple instead, for example `COUNTED_BY_LANG = {"java": (...)}` with `COUNTED` as the default. Pick it after `load_map` (`:68`), and use it in the check at `:82` and the string built at `:95`.
  - The Java tuple must still contain `not-in-surface`, because recall writes it at `:92`, and `refused-path`, because `corpus.py files` writes it at `corpus.py:212`.
  - Whether Java also prints Python's zero-valued categories (`dunder`, `private-name`, …) is a Gate 3 choice.
- **Not-in-surface for Java:** change `:74` to `doc["lang"] in ("python","java")`. The Go path stays as it is.
- **Java kinds in `forms_for`:**
  - The first test (`:40`) matches a kind named `method`, and `:53` matches `field`. So Java needs distinct kind names, or a `lang` argument (the signature `(sym, role)` has none), tested **before** `:40`.
  - A method or constructor reference counted as a form (`File::new`) also has to be kept out of the function-value branch at `:134-135`. It is `values` today whenever `ref` is not a form and the kind is `func/method/function`.
- **C27 hierarchy groups:** after `:121`, merge Java-only groups into `alias` under `if doc["lang"] == "java"`. That covers both recall (`:136`) and precision (`:139`). Separately, `common.py:30/180` needs a `"java"` key, or a guard, before `name_groups` can run. Note that `alias` ignores the facet (`:121`), while C27 says members cover each other only when they share a label (role and facet).
- **JDK fingerprint check (C20):** run it right after `load_surface` (`:69`), only for `lang == "java"`, with a new exit code (2 and 3 are taken) and no TOTAL.
  - `surface_header` (`common.py:100-114`) parses only `# split` and `# package`, so the fingerprint header needs a new reader.
  - If the oracle is meant to carry the fingerprint, note that a new `#` tag in the TSV is rejected at `:81` unless it is whitelisted at `:78`.
- **`#file` lines:** the Java oracle must write `#file` for every checked file, otherwise every point is dropped at `:113`.

## 2. tools/floor.py (95 lines)

**Declarations:** `:28` `MARKER = "nolint:.*gosec"`; `:31` `main()`.

**Command line:** `floor.py ROOT RECORDS [--misses] [--marker BRE] [--ext .go] [--comment //] [--next-line | --same-line] [--label gosec-reviewed] [--files LIST] [--allow-empty]` (`:32-48`). Next-line is the default (`:44`).

**Exit codes**
- 0: success, or no markers with `--allow-empty`.
- 1: `SystemExit(msg)`, when grep fails on `--files` (`:69`) or no markers are found without `--allow-empty` (`:85`).
- 2: an argparse error.

**How it works**
- Records are indexed by `(file, start line)` only (`:52-55`); `end_line` is never read. A point covers a line only when it **starts** there.
- Without `--files`, it runs `grep -rn --include=*EXT` (`:58-60`).
- With `--files`, it runs `grep -nH --null` in batches of 500 (`:61-72`).
- In next-line mode, a line that begins with `--comment` moves the site to the next line and re-reads the file (`:76-78`).

**Output (stdout)**
- `{label} lines covered: {hit}/{n} ({pct:.0f}%)` (`:87`).
- `{label} lines covered: 0/0 (no markers in scope)` (`:81`).
- With `--misses`: `  miss {f}:{ln}  {code[:100]}` (`:91`). This prints **source text**, which C22 forbids for the Java floor.

**What pins the current output:** `test_floor.py:21-24` compares the Go stdout byte for byte with a fixture's `expected.txt`.

**Question: where the declaration-span mode fits**
- Add a flag such as `--spans FILE`, mutually exclusive with `--marker/--ext/--comment/--next-line/--same-line`, so the existing argparse paths are untouched.
- In span mode:
  - Replace the grep block (`:57-79`) with parsing of `file start end` lines. A `kind` column is needed for C22's type-level split.
  - Index the records by file, not by `(file, line)` (`:52-55`).
  - Replace the hit test (`:86`) with "some point with `start <= p.line <= end`". Whether the point's `end_line` must also fall inside the span is a Gate 3 choice.
- Print type-level markers on a second line only in span mode, so Go and Python stdout does not change.
- Span-mode `--misses` must print ids, `file:line` and function names, never `code`.
- Keep the empty-input refusal (`:80-85`).

## 3. tools/feed.py (224 lines)

**Declarations**
- `:17` `CWE_RE`.
- `:20` `listify(v)`.
- `:26` `flatten_trace(node, acc, depth=0)`: flattens nested `CliLoc`/`CliCall` into hops, to a depth of 64.
- `:49-51` `_SRC` (cache), `_TOP` and `_VAR` (Go regexes).
- `:54` `go_package_decl(path, line)`: finds the Go package-level `var` that encloses a closure.
- `:80` `_in_var_block(src, i)`.
- `:91` `is_test(path)`.
- `:101` `main()`.

**Command line:** `feed.py SCAN_JSON --root R [--kind audit|vuln|all] [--min-severity INFO|WARNING|ERROR]`
- stdout: one JSON record per line.
- stderr: one JSON stats line (`:220`). Keys are `total, refused_path, vuln/audit/unlabelled, with_trace, overlay_duplicate, emitted`, and a key appears only when its count is non-zero.
- Exit codes: 0; 2 for argparse; 1 for an uncaught exception.
- A path containing `\t`, `\r` or `\n` is refused and counted (`:117-119`).

**Record schema (`:166-203`)**
- Top level: `id` (fingerprint), `kind`, `rule` (last segment of `check_id`), `says`, `code` (up to 400 chars of source), `bindings`, `flow`, `fix`.
- `where`: `file, line, end_line, function, function_line, scope, test`.
- `labels`: `role, facet, api, severity, category, technology, cwe, owasp, confidence, likelihood, impact, origin (map|overlay)`.
- Overlay duplicates of a map record are dropped by the key `(file, line, end_line, api, role)` (`:208-216`).

**`is_test` (`:91-98`):** a `.py` file is a test by pytest names or a `/tests/` or `/testing/` directory. **Every other extension falls through to the Go rule** (`_test.go` or `/testdata/`), so a `.java` file is never flagged today.

**Anchor fallback (`:155-164`)**
1. `enclosing_context` from the engine.
2. `$F` binding when the matched lines start with `func` (Go only).
3. `.go` → `go_package_decl`, giving scope `package-var`.
4. `.py` → `<module>`, line 1, scope `module`.
5. Anything else → `scope="package"` with `function=None`.

**Question: the `.java` additions**
- `is_test`: add a `.java` branch before the Go fallback at `:98`, flagging a `src/test/` path segment as the architecture's Fit row asks.
- Anchor: add an `elif not fname and r["path"].endswith(".java")` branch before `:163`, for code outside a method: field initializers, initializer blocks, enum constants, and lambdas in fields. **Which cases Opengrep's Java `enclosing_context` already covers is unmeasured.** Also, the `$F` branch at `:157` requires `startswith("func")`, so a match on a Java method declaration would not name itself through `$F`.
- C22 flags (escapes outside literals, bidi controls on hit lines): add them as new stats counters. The stats line prints only keys that were touched, and `test_feed.py:58` already relies on that for Go, so Go and Python stderr stays the same. `code` still carries source text, which C22 has to reconcile.

## 4. tools/corpus.py (222 lines)

**Declarations**
- `:15` `ROOT`.
- `:17` `Corpus = namedtuple(name repo commit langs paths exclude)`.
- `:19-20` `NAME`, `SHA`.
- `:23` `ConfigError`.
- `:27` `load(config)`: validates name, https repo, 40-hex commit, and `paths`/`exclude` as non-empty relative globs. **`langs` is read (`:49`) but never validated.**
- `:68-70` `GIT`, `GIT_ENV` (fsmonitor and hooks off, `GIT_*` stripped, LFS smudge skipped).
- `:73` `git(tree, *args, **kw)`.
- `:77` `verify(c, tree) -> None|reason`: rejects a symlink, a missing tree or a non-toplevel tree, requires HEAD to equal the pin, and rejects an unclean `status` or any `ls-files -v` tag other than `H`.
- `:99` `in_scope(rel, c)`.
- `:105` `refused_name(raw)`: refuses names that are not UTF-8, not printable, or start with `#`.
- `:115` `files(c, tree) -> (sorted raw paths, refused count)`: keeps only regular index entries (mode 100644/100755) that are not symlinks and resolve inside the root, then compares `hash-object --no-filters` with the index oid.
- `:154` `fetch(corpora, cdir)`.
- `:174` `main(argv)`.

**Command line:** `corpus.py [--config] [--corpus-dir] fetch [NAMES…] | verify NAME | files NAME --refused TSV`
- Exit 2: config error or unknown name (`:187-196`).
- Exit 1: verify failed, or no in-scope files (`:199-215`). A git failure is a `SystemExit(msg)`, also exit 1.
- `files` writes the paths to stdout as raw bytes (`:216`) and writes one `#count\trefused-path\t-\tN` line per refused file to `--refused` (`:210-212`).
- Messages go to stderr.

**The `.py` hard-coding:** `:7` (docstring), `:116` (docstring), `:127` (`rel.endswith(".py")`, the actual filter), and `:214` (`no in-scope .py files`).

**Scope matching (`:99-102`)**
- A glob ending in `/` is a **literal prefix** (`rel.startswith(g)`).
- Any other glob uses `fnmatchcase` against the whole relative path, where `*` also crosses `/`.
- An empty `paths` list admits everything. `exclude` uses the same matching.

**Question: the `.java` additions**
- Make the extension a parameter at `:127` and `:214`. It can come from `c.langs` (for example `{"python": ".py", "java": ".java"}`, which would also give `langs` its first validation) or from a `--ext` argument.
- The safety filters (`:131-150`) then apply to `.java` unchanged, as C22 requires.
- The Java Fit row's `paths` (`src/main/java/` and the four Stapler roots) all end in `/`, so they are prefix matches.

## 5. tools/scan.sh (86 lines) and tools/test-rules.sh (50 lines)

**scan.sh:** `scan.sh TARGET RULESET...`. It sources `_common.sh`, where `resolve_engine` checks `$OPENGREP_BIN`, then `engine.yaml` `bin:`, then `PATH`, and prints an error otherwise (`_common.sh:8-18`).
- `DEPTH` defaults to `-1` (`:20`). `TAINT=(--taint-interfile --taint-interfile-depth=$DEPTH --taint-intrafile --dataflow-traces --output-enclosing-context)` (`:21-22`).
- Exits 1 with no ruleset (`:23`). Output name is `scan-results/$(basename TARGET)` (`:26`).
- **`SCAN_FILES` mode (`:32-47`):**
  - Removes the old json, reads the list with globbing off, and exits 1 if the list is empty.
  - Runs **one JSON call with `--timeout 0`** (`:42`), sending engine stderr to `NAME.err`.
  - stdout is `==> scanning N listed files …`, `==> wrote:`, the path, and `    N findings, M errors` last. The Makefile reads that last line with `tail -1`.
- **Default mode (`:49-86`):** two calls, json and sarif, **with no `--timeout`**, plus a markdown report and a depth-truncation warning.
- `set -euo pipefail` means an engine failure exits non-zero.
- `test_scan.py:51-61` pins the argv for both modes.

**test-rules.sh**
- For every `rules/**/*.yaml` (found with `find`, so Java is picked up automatically), fixtures are `tests/<lang>/<base>.*` (excluding `.fixed.`) plus `tests/<lang>/generated/<base>/*` (`:17-19`).
- Each fixture is one run: `"$OG" scan --test --config "$rule" "$fixture"`. **No `--timeout 0`** is passed (`:25`).
- It also checks that every rule id has a `ruleid:` fixture line (`:37-43`). Java `// ruleid:` comments match the regex there.
- stdout: `  ok …`, `  FAIL …` (first 20 lines), `  ?  … no fixture`, and `--- passed= failed= no-fixture= ---`.
- Exit codes: 2 when nothing was tested, 1 on any failure, else 0.
- Gate 3 must measure whether `--test` accepts `--timeout 0`; this is unmeasured.

## 6. tools/limit.py (94 lines)

**Declarations:** `:15` `kill_group(pgid)`: sends SIGKILL to the group up to 500 times, 10 ms apart. `:29` `main(argv)`.

**Command line:** `limit.py --seconds N [--mem-mb M] -- CMD…`
- The child runs in a new session. `--mem-mb` sets `RLIMIT_AS`; macOS does not enforce it and prints `limit: --mem-mb is not enforced on macOS`.
- Exit codes:
  - the child's own status on a normal exit;
  - 124 on timeout, with stderr `limit: CMD0: timed out after Ns`;
  - 127 when the child cannot start;
  - 128+signal when limit.py itself is signalled;
  - 128+signal when the child dies of a signal (`128 - rc`, since `rc` is negative);
  - 2 for argparse errors, such as a missing command or non-positive seconds or memory.
- The Makefile's `LIMIT` always passes `--mem-mb $(LIMIT_MEM_MB)`, which is 8192 (`Makefile:128-129`).
- **Unmeasured risk:** on Linux, `RLIMIT_AS` also bounds the JVM's reserved virtual memory, not just the `-Xmx4g` heap from C21.

## 7. Makefile (186 lines)

**Variables**
- `:17-18` `GO_MAPS := $(shell grep -l '^lang: go' $(MAPS))` and the same for `PY_MAPS` with `python`.
- `:21` the `.PHONY` list.
- `:109-111` `GO_CORPORA`, `ORACLE_EXT`.
- `:120-130` `CORPUS_YAML`, `CORPUS_DIR`, `PY_CORPORA := pip borg`, `ORACLE_PIP ?=`, `FREEZE`, `FILES_SECONDS ?= 120`, `ORACLE_SECONDS ?= 1800`, `SCAN_SECONDS ?= 1800`, `LIMIT_MEM_MB ?= 8192`, `LIMIT`, `CORPUS`.

**Targets**
- `check` (`:23`) runs `validate drift unit test`.
  - `drift` (`:38-40`) loops `coverage.py --check` over every map.
  - `unit` (`:44-45`) runs `.venv` unittest discovery.
  - `test` (`:47-48`) runs `tools/test-rules.sh`.
- `oracle-venv` (`:59-62`): makes the venv, installs the build requirements (hash-pinned, binaries only), then mypy with `--no-build-isolation --no-binary mypy`.
- `oracle-test` (`:64-66`): checks that mypy is present, then runs `ORACLE_REQUIRED=1 $(ORACLE_PY) -m unittest discover -s tests/tools`.
- `surface-python` (`:81-87`):
  1. Check for mypy.
  2. `$(ORACLE_PY) build/surface_python.py --previous $(PY_SURFACE) --keep $(PY_SURFACE) > $(PY_SURFACE).new || { rm -f …new; exit 1; }`.
  3. `mv` the new file into place.
  4. `@grep -vc '^#'` to print the item count.
- `regress` (`:132`) runs `regress-go regress-python`.
- `regress-go` (`:134-154`), with `SHELL := bash` and `set -euo pipefail`:
  1. Check each corpus directory exists, then `go build` the oracle.
  2. Per corpus: `echo "== c"`, then oracle → overlay → `scan.sh` (default mode, rules plus overlay) → `tail -1` of the scan output → feed (stderr to /dev/null).
  3. Per map, recall twice (`--map-only` and without). The output block is skipped when the TOTAL contains `sites 0,`; otherwise it prints `  <map>`, `    map      TOTAL…` and `    +overlay TOTAL…`.
  4. The floor runs only if the corpus contains a `nolint:.*gosec` line.
  5. `compose` twice.
  6. Every step fails with `error: $c: <step> failed`.
- `regress-python` (`:156-183`):
  1. `mkdir`, take a `freeze --all` snapshot, and set an EXIT trap that takes a second snapshot and compares them.
  2. Per corpus: `echo`, `corpus verify`, `LIMIT files` (writes `.refused.tsv`), `rm` the old oracle files.
  3. Run the oracle under `LIMIT` for linux, darwin and win32, then merge them with `LC_ALL=C sort -u`.
  4. Append the refused lines after the dedupe.
  5. Run `SCAN_FILES=… LIMIT scan.sh … rules/python`; on failure, `rm` the json.
  6. `tail -1`, feed, then per map one recall (with `--scan`, without `--map-only`), printing `  <map>` and `    map      TOTAL…`.
  7. Run the floor with `'#\s*nosec' --ext .py --comment '#' --same-line --label nosec-reviewed --files … --allow-empty`.
  8. Run `compose source-sink`.

**Question: the shape of the new targets**
- **`surface-java`**, copied from `:81-87`:
  - `JAVA_HOME :=` an absolute Cellar path (C20) and `JAVA_SURFACE := coverage/java-api-surface.txt`.
  - A guard line: `$(JAVA_HOME)/bin/javac` exists, and the fingerprint matches the surface header.
  - `$(PY) build/surface_java.py --previous $(JAVA_SURFACE) --keep $(JAVA_SURFACE) > $(JAVA_SURFACE).new || { rm -f …; exit 1; }`, then `mv`, then `@grep -vc '^#'`.
- **`JAVA_MAPS := $(shell grep -l '^lang: java' $(MAPS))`** next to `:17-18`, plus `JAVA_CORPORA := remoting stapler`, and `regress-java` added to `:132` and `:21`.
  - An empty `JAVA_MAPS` would make the recall loop do nothing without any error. Following the "a script that reports success on zero work" rule, `regress-java` should refuse that.
- **`regress-java`**, copied from `:156-183`:
  - `SHELL := bash`, `set -euo pipefail`. The EXIT trap hashes the jar directory (C19) instead of running `pip freeze`.
  - Per corpus: `verify` → `LIMIT files` (Java) → check jars against the lock → `LIMIT --seconds $(ORACLE_SECONDS)` oracle writing to a temp file, renamed on exit 0 (C21), with the refused lines appended → `SCAN_FILES=… LIMIT scan.sh … rules/java` → feed → recall per `JAVA_MAPS` with `--map-only` → a non-zero `error-file` count fails the run (C21) → span-mode floor → `compose source-sink`.
  - Keep the `error: $c: <step> failed` message contract.
- **Java test target:** `oracle-test` only runs a unittest discovery, so Java tests sit in `tests/tools/` and need their own skip condition (see §9).

## 8. corpus.yaml (44 lines)

- **Schema:** `corpora:` is a list of `{name, repo (https), commit (40 hex, quoted), langs (list, not validated), paths?, exclude?}` (`corpus.py:27-61`).
- **Stapler** (`:29-32`): `https://github.com/jenkinsci/stapler`, commit `794e4799238d458f20cd7e1a391ab16f80bc5ee4`, `langs: [java]`, with **no `paths` or `exclude`**. It is a bundled-rule baseline today.
- **Java additions (architecture Fit row):**
  - Stapler gets `paths: [core/src/main/java/, jelly/src/main/java/, groovy/src/main/java/, jsp/src/main/java/]`.
  - A new remoting entry, commit `a37faa305d6de11901911082432e6d72746eae20`, with `paths: [src/main/java/]`.

## 9. tests/tools/test_regress.py (219 lines)

**Declarations**
- `:16-17` `ROOT`, `SCRATCH`.
- `:19-26` `HAVE_MYPY` and `needs_mypy`. With `ORACLE_REQUIRED` set, a missing mypy raises.
- `:28-32` `GIT_ENV`, `MAKE_ENV` (drops `MAKEFLAGS`, `MFLAGS`, `MAKELEVEL`).
- `:34` `ONE_ENTRY_MAP` (Python, `os.getenv`).
- `:44` `GO_MAIN`.
- Helpers: `:61` `git`, `:66` `stub`, `:72` `errors` (lines starting `error:`), `:76` `totals` (lines containing `TOTAL`).
- `:80-81` `@needs_mypy class Regress`, with `setUp`, `tearDown` (removes `scan-results/<name>.*`), `corpus(files, links, lang)` and `python_corpus()`.

**What it overrides:** `make(target, *overrides, env)` (`:121-128`) always passes `CORPUS_YAML` and `CORPUS_DIR`. For `regress-python` it adds `PY_CORPORA`, `PY_MAPS` and `FREEZE`. Individual tests add `GO_CORPORA`, `ORACLE_PIP`, `ORACLE_SECONDS`, `SCAN_SECONDS` and env `OPENGREP_BIN`.

**What it asserts**
- T21 (`:130`): exit 0; exactly one TOTAL, containing `; counted ` and ` refused-path=4`; no hostile name in the merged oracle.
- T33 (`:148`, `:157`): the last error is `.venv-oracle changed during regress`; `freeze --all` is called twice; when a step fails, both errors appear in order and there is no TOTAL.
- T22a (`:168`): a failing Go engine gives exactly `error: <name>: scan failed` and no TOTAL.
- T22b (`:179`): `timed out after 1s`, `oracle failed`, no TOTAL.
- T22c (`:190`): the scan is stopped in under 10 s, `tools/scan.sh: timed out after 1s`, `scan failed`, no TOTAL, and the json is removed.

**For Java:** add `JAVA_CORPORA`, `JAVA_MAPS`, and the jar-directory and `JAVA_HOME` overrides in `make()`. Put the Java cases in a **separate class**: `Regress` is skipped entirely without mypy (`:80`), which has nothing to do with a JDK. The Java class should skip on a missing pinned JDK and error under a required flag, the same way `ORACLE_REQUIRED` works.

---

**Tier:** Manual (direct file reads).

**Limitations**
- SMTC is broken in this session, per your instruction, so no SMTC leg ran and no structural or graph evidence was collected. Every claim above comes from reading the text of the files.
- Not verified or measured: whether Opengrep's Java `enclosing_context` anchors code outside a method; whether `scan --test` accepts `--timeout 0`; how the JVM behaves under `RLIMIT_AS=8 GiB` on Linux.

**SMTC receipt**
- `smtc context from-files` / `smtc map` (core): not run. Your instruction stated SMTC is broken; no failing argv was captured.
- `inspect file`, `analyze architecture`, `inspect imports`, `deps reverse`: not run, for the same reason.

**Files read**
- <repo>/tools/recall.py
- <repo>/tools/floor.py
- <repo>/tools/feed.py
- <repo>/tools/corpus.py
- <repo>/tools/scan.sh
- <repo>/tools/test-rules.sh
- <repo>/tools/limit.py
- <repo>/tools/_common.sh
- <repo>/Makefile
- <repo>/corpus.yaml
- <repo>/tests/tools/test_regress.py
- <repo>/tests/tools/test_recall.py
- <repo>/tests/tools/test_floor.py
- <repo>/tests/tools/test_scan.py
- <repo>/build/common.py
- <repo>/docs/plans/java-map/02-architecture.md
