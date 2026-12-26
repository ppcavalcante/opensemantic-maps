# Repository structure: Java map (Gate 2 grounding)

sf-repo-view, 2026-09-29, manual tier (SMTC `map` returned `analysis_failed`). Saved verbatim by the main agent.

The SMTC core leg failed, so under the card's rules the verdict is FAILED, and everything below comes from reading files directly (manual tier). All six items are answered with citations. All paths are relative to `<repo>`.

**Verdict: FAILED** (SMTC `map` returned `analysis_failed`; the briefing below is manual evidence.)

## 1. What a new language must supply

**Loading and dispatch.** `generate.py`, `validate.py` and `overlay.py` load `lang.<doc["lang"]>` (`build/generate.py:46`, `build/validate.py:34`, `build/overlay.py:101`). `generate.py` writes `rules/<map-stem>/poi-<role>.yaml` (`generate.py:87-94`) and fixtures under `tests/<stem>/generated/poi-<role>/NN.<EXT>` (`:138-142`). Rule ids take the form `poi-<lang>-<role>-<facet>--<api with / and . replaced>` (`:39-40`), and each rule carries `languages: [lang]` (`:81`).

**What `build/lang/<lang>.py` must export.** These are the names `generate.py`, `validate.py` and `overlay.py` use:

| Name | Used at | Go / Python today |
|---|---|---|
| `EXT` | `generate.py:141,147` | `go.py:28` `"go"`; `python.py:37` `"py"` |
| `BASE_SURFACE` | `generate.py:51-52` | Go stdlib path (`go.py:31`); `None` (`python.py:38`) |
| `Index(surface)` | `generate.py:53` | `go.py:98` (constructors from signatures); `python.py:81` (reads `bases=`/`returns=`/`type=`/`aliases=`, `:86-116`) |
| `VIA`, `VIA_ENUM` | `generate.py:63`, `validate.py:47` | `go.py:193-194`; `python.py:40-41` |
| `WRITE_ROLES` | `generate.py:130` | `("config","sink")` in both |
| `matching(sym, lab, idx, via)` | `generate.py:67` | `go.py:276`; `python.py:332` |
| `imports_for`, `qualifier`, `synth`, `by_name`, `name_hits`, `render` | `generate.py:102-142` | `go.py:321-459`; `python.py:53, 410-581` |
| `not_assigned` | `overlay.py` | `go.py:298`; `python.py:349` |

A `tricky: true` entry needs a hand-written fixture at `tests/<stem>/poi-<role>.<EXT>` (`generate.py:144-152`). `tools/test-rules.sh:14-19` pairs `rules/<dir>/<base>.yaml` with `tests/<dir>/<base>.*` plus `generated/<base>/*`. That pairing works for any language.

**Surface file format** (`build/common.py:72-97`):
- One line per symbol with five tab-separated fields: `id  kind  since  deprecated  detail`. `deprecated` is `-` for none.
- Comment lines start with `#`.
- `# package <path> <name>` lines set the qualifier map `PKG_NAMES` (`:80-83`). Go framework surfaces use them, e.g. `coverage/go-ext-gin-api-surface.txt` line 3.
- A `# split: module` header turns the `# package` lines into the module list that ids are split against, longest module first. All of them must come before the first symbol line (`:73-87`, `split_api` at `:41-46`).
- Without that header, the Go rule applies: the package ends at the first `.` after the last `/` that is followed by an uppercase letter (`:47-53`). `surface_header` then returns `("go", None)` (`:100-114`).

**How ids are formed:**
- Go: `<pkgpath>.<Name>` or `<pkgpath>.<Type>.<Member>` (`build/surface_go.py:17`). Kinds are func, method, field, type, imethod and var.
- Python: `<module>.<name>` or `<module>.<Class>.<member>` (`schema/map.schema.json:116`). Kinds are function, class, variable, alias, method, attribute and property.
- `Sym.owner` and `Sym.member` come from rsplit and split on `.` of the part after the package (`common.py:18-24`).

**Detail field.**
- Go: the raw signature text (`surface_go.py:21`). `go.py` parses it (`split_sig`, `go.py:75`).
- Python: `;`-joined `platforms= added= removed= aliases= bases= returns= type=` (`build/surface_python.py:253-258`).
- Only `bases`, `returns`, `type` and `aliases` have consumers (`python.py:91-95,114,141,164,551`). I found no reader of `added`, `removed` or `platforms` in `build/` or `tools/`, which agrees with CLAUDE.md Known limit (k).

**`since` and `as_of`.** `vkey` knows three version formats: `go1.N`, `vX.Y.Z` and `mypyX.Y.Z` (`common.py:56-65`). A glob exclusion covers a symbol only when `since <= as_of`, and mixing formats raises (`:161-167`). Python's `since` is the tool version `mypy2.3.1` (`surface_python.py:50`), carried forward from `--previous` (`:232-244,337`). Go's `since` is the language release (`surface_go.py:143-144`).

**Places that name Go or Python by hand, which Java would have to join:**
- `schema/map.schema.json:16-19`: the `lang` enum is `["go","python"]`. `:38-112` is one `if lang==python / else` pair. The else (Go) branch's api pattern `…\.[A-Z]…(\.[A-Z]…)?$` (`:86`) requires uppercase members and at most two segments, so it would reject `java.lang.Runtime.exec`. Its `as_of` pattern is at `:95` and its `kinds` enum at `:98-106`. Java needs a third branch.
- `build/common.py:30`: `NAME_KINDS` is a dict keyed `go`/`python`. It is only read for `via: import` entries (`:180`).
- `build/common.py:60-61`: the `vkey` formats.
- `tools/recall.py:31,44`: imports `lang.python.WRITE_ROLES`.
- `tools/recall.py:39-59`: `forms_for` branches on kind names. `method` and `field` would fall into the Go branches.
- `tools/recall.py:74`: `python = doc["lang"]=="python"` decides whether an oracle id missing from the surface is fatal.
- `tools/feed.py:91-98`: `is_test` knows only Go and Python conventions.
- `tools/feed.py:159-162`: the anchor fallback for code outside a function knows only `.go` and `.py`.
- `tools/corpus.py:116,127,214`: `files` lists only `.py`.
- `tools/floor.py:28,37`: the defaults are the Go marker and `.go`.
- `build/overlay.py:78-88`: the per-project overlay is Go-only (`*.go` scopes, Go oracle `#fact` lines).
- `tools/compose.py:99-107`: `source-sink-calls` reads the Go oracle's `#call` lines.
- `Makefile:17-18`: `GO_MAPS` and `PY_MAPS` are picked by `grep '^lang:'`.
- `Makefile:132-183`: `regress: regress-go regress-python`, each with its own recipe.
- `tests/tools/test_regress.py:6-7,124-125`: overrides `PY_CORPORA`/`PY_MAPS`.

**Inference (not measured):** Java 8 has uppercase package segments, such as `org.omg.CORBA`. The Go split rule would cut `org.omg.CORBA.ORB` into package `org.omg`, name `CORBA.ORB`. A `# split: module` surface avoids that.

## 2. The surface builders

**`build/surface_go.py`**
- **Input:** `$GOROOT/api/go1*.txt`, sorted by version (`:110-112`). Constants, `internal` packages, embedded types and unexported interface methods are skipped (`:46-47,58-70,127`). Package `unsafe` is added by hand (`:93-103,146-147`).
- **Since and deprecation:** `since` is the first `go1.N` file that lists the symbol (`:143-144`). `deprecated` is the version of the first `//deprecated` line (`:129-135`).
- **No removal tracking:** the API files are append-only, so nothing is ever marked removed.
- **Output:** a 4-line header, then sorted tab-separated lines (`:149-155`). Run with `make surface` (`Makefile:72-74`).
- **Framework surfaces:** built by the Go program in `build/surface_gomod/` from `coverage/go-ext.yaml` (`Makefile:90-96`). There `since` is the module version.

**`build/surface_python.py`**
- **Input:** the typeshed bundled in mypy 2.3.1, pinned by version and sha256 (`check_pins`, `:278-281`; `resolve.py:24-31`).
- **Builds:** `VERSIONS` is 3.10 through 3.15 (`:101`) and `resolve.PLATFORMS` is linux, win32 and darwin, giving 18 builds (`:295-309`). Each version builds the public modules whose `stdlib/VERSIONS` range covers it (`live`, `:266-269`; `stub_modules`, `:65-87`).
- **Merging (`merge_versions`, `:149-229`):**
  - Ids linked through `aliases` are folded into one survivor. The id present at 3.14 wins; otherwise the newer one does. A tie, two survivors or a chain is an error (`_fold`, `:124-146`).
  - Details come from the 3.14 build if the item is there, else from the newest version that has it (`DETAIL_VERSION`, `:102,196`).
  - Platforms are unioned. The callable kind wins a kind conflict (`:197-211`).
- **How removal is marked:**
  - `added=` is the first version the item is present in, written only when that is after 3.10.
  - `removed=` is the last present version plus one, written only when that last version is before 3.15 (`:219-225`).
  - An item counts as present when it, or a spelling of it or of its owner, exists at that version (`present`, `:181-191`).
- **`--keep FILE`:** every id in FILE must still be an item, or the build exits 1. `KEEP_EXEMPT` is empty, and making it non-empty needs the user's approval (`:103-105,247-250,320-323`).
- **`--previous`:** carries each id's `since` forward (`:232-244`).
- **Output:** 4 header lines including `# split: module`, one `# package m m` line per module, the column header, then the items (`:330-338`).
- **Failure behaviour:** no stdout on any failure (`:36-40`). `make surface-python` writes to `.new` and moves it into place only on success (`Makefile:83-87`).
- **Shared resolver:** the surface builder and the oracle both go through one resolver, `tools/oracle/python/resolve.py` (`resolve.py:2-4`), so they cannot disagree on a name. This is a direct precedent for C9 and C10.

## 3. The oracle contract, recall and floor

**Record format.** Four tab-separated fields: `<id>  <form>  <file>  <line>`.

**Go oracle** (`tools/oracle/go/main.go:10-29,120-131`):
- Forms: `call`, `ref`, `write`, `key`, `lit`, `decl`.
- Also writes `#file - <file> 1`, `#call <callee file:line> <caller file> <caller line>` (`:344-350`) and `#fact kind pkgdir name owners` (`:540`).
- Resolves only the stdlib plus the `$ORACLE_EXT` prefixes (`:79-100`). Test files are excluded.

**Python oracle** (`tools/oracle/python/oracle.py:14-50`):
- Forms: `call`, `write`, `ref`, `value`, plus `#file` lines.
- `#count <category> <file> <line>` covers the categories `any`, `unchecked`, `shadowed`, `removed-module`, `dunder`, `private-name`, `not-in-surface` and `ambiguous`.
- Runs at 3.14, once per platform. The three runs are merged with `sort -u` (`Makefile:170-173`).
- Paths the corpus refuses are appended as `#count refused-path` lines (`Makefile:174`; `tools/corpus.py:211-212`).

**How `tools/recall.py` reads it:**
- **Parsing:** `#call` and `#fact` lines are skipped. Any other line must have 4 fields and a numeric line number, and `#count` must use a category in `COUNTED`; otherwise it exits 2 (`:34-37,76-84`).
- **Python-only check:** an id not in the surface counts as `not-in-surface`, and a non-zero count exits 3 (`:91-99`). For Go, ids of other maps are simply never looked up.
- **Matching key:** oracle `(api, form)` gives a set of `(file, line)` sites. POI records keyed `(labels.api, labels.role)` give `(file, line, end_line)` (`:71,109-118`). A site is covered when the point is in the same file and `start <= site line <= end` (`:137`). Name-group members cover each other (`:121,136`).
- **Denominator:** per entry and label, the sites for `forms_for(kind, role)` (`:39-59,129-132`). It excludes:
  - `match:` entries (`:125`);
  - files without a `#file` line (`:113`);
  - test points (`:113`);
  - with `--scan`, files the engine did not read, reported separately as `unread` (`:101-107,131-132`).
- **Reported separately:** function values (`ref`/`value` of callables) (`:134-135`).
- **Other figures:** `--map-only` drops overlay points (`:115`). Precision is points minus over-matches, over points (`:153`).

**`tools/floor.py`:**
- The default marker is `nolint:.*gosec` in `.go` files, applied to the next line when the directive is on a line of its own (`:28,37-44,76-78`).
- Python passes `--marker '#\s*nosec' --ext .py --comment '#' --same-line --label nosec-reviewed --files … --allow-empty` (`Makefile:181`).
- A language picks its marker only through these arguments. No marker is registered per language.
- A point covers a marked line when it starts on that line (`:55,86`).
- Only same-line and next-line markers are supported. A marker that applies to a whole declaration (a Java annotation, for example) is not.
- Go runs the floor only when the corpus contains a marker (`Makefile:151`).

## 4. Corpora and the `regress` target

**`corpus.yaml`.** Each entry has `name`, `repo` (https), a 40-hex `commit`, `langs`, and optionally `paths`/`exclude` globs relative to the corpus root. A glob ending in `/` matches as a prefix (`corpus.yaml:4-44`; validated at `tools/corpus.py:27-61`; scope in `in_scope`, `:99-102`). `stapler` is already pinned with `langs: [java]` (`corpus.yaml:29-32`) and is fetched to `corpus/stapler`.

**`tools/fetch-corpus.sh`** calls `corpus.py fetch` (`:8`), which clones and checks out the pin, then runs `verify`: HEAD equals the pin and the tree is clean, including skip-worktree entries (`corpus.py:77-96,154-171`). `files NAME --refused TSV` lists the in-scope files, but only `.py` ones (`:115-151`, the hard-coded `.py` at `:127`). Git runs with a hardened config and environment (`:68-74`).

**Makefile wiring:**
- `regress-go` (`Makefile:134-154`), per corpus: build the oracle, run it with `ORACLE_EXT`, build the overlay, run `scan.sh` over all of `rules`, run `feed.py`, then `recall.py` twice per Go map (`--map-only` and with the overlay), then the floor if the corpus has markers, then `compose` `source-sink` and `source-sink-calls`.
- `regress-python` (`:156-183`), per corpus:
  - checks that the `.venv-oracle` pip freeze is the same before and after the run;
  - `corpus verify`, then `corpus files` under `limit.py`;
  - the oracle for three platforms, then the merge;
  - `SCAN_FILES=… scan.sh … rules/python`, with `--timeout 0` (`tools/scan.sh:32-46`);
  - `feed.py`, `recall.py` per Python map, the `nosec` floor, and `compose source-sink`.

**What a Java corpus would need:**
- a `JAVA_CORPORA` list;
- `JAVA_MAPS`, picked by `grep '^lang: java'`;
- a `regress-java` recipe added to `regress:` (`:132`);
- `.java` support in `corpus.py files`;
- an oracle that writes the 4-column contract.

## 5. The bundled-rule cross-check

`docs/plans/python-surface-gaps/evidence/crosscheck-static.py` (49 lines):

**Inputs:**
- `maps/python.yaml` and its dispositions from `coverage.dispositions` (`:4-5`);
- the `aliases=` fields of `coverage/python-api-surface.txt` (`:7-13`);
- the bundled rules at `../opengrep/tests/semgrep-rules/python`, pinned at `f0a382de` (`:15`).

**Method.**
- It walks the pattern strings of each rule whose `languages` include `python` (`:29-31`). It skips `message`, `metadata`, `fix`, `id` and similar keys (`:24-26`).
- It extracts dotted names whose first segment is a top-level surface module (`:14,17,36-37`).
- Each name is resolved through the surface or its aliases to `mapped`, `excluded`, `unreviewed` or `not-in-surface` (`:40-41`).
- Output goes to `/tmp/xc/static.json`, plus counts printed to stdout (`:43-49`).
- `crosscheck-names.md` then sorts the `not-in-surface` names into in scope and out of scope by hand.

**Is it language-specific?** Yes, in its hard-coded map, surface, rules directory and language filter. The method itself would carry over. There is also a measured limit for Java: only 24 of the 122 bundled Java rule files spell a `java.`/`javax.`-qualified class, e.g. an `exec` call on a receiver typed `java.lang.Runtime`, and `javax.crypto.Cipher.getInstance("AES")`. Others use bare names such as `new ObjectInputStream(...)` (grep over `../opengrep/tests/semgrep-rules/java`). The qualified-token regex would therefore miss most Java names unless imports or simple names are resolved.

## 6. What already exists for Java

- **Code, rules, fixtures, maps, surfaces:** NOT FOUND. There are no `*.java` files, no `rules/java`, `tests/java`, `maps/java*`, `build/lang/java.py` or Java surface, and nothing under `tools/oracle/` for Java. I searched `find -name '*java*'` and a case-insensitive grep for "java" outside `corpus/` and the venvs.
- **`seed/`:** Go only (`cmdi-from-request.go/.yaml`, `go-poi-inventory.yaml`).
- **Corpus:** `stapler`, pinned at `794e47992`, used as the bundled-rule baseline. It has 345 Java files, 340 scanned; the 122 Java rules gave 81 findings, 80 of them LOW (`docs/BASELINES.md:13,25,34`; `docs/ENGINE-NOTES.md:332`).
- **`docs/ENGINE-NOTES.md`:**
  - §3 `:168-174`: Java interface dispatch resolves with `--taint-interfile` (1) and not with `--taint-intrafile` (0).
  - §4 `:181-182`: the engine uses the class hierarchy without checking which classes are instantiated (it reports `Evil`, which is never instantiated).
  - §7 `:291`: typed metavariables work in Java; `run((String $X))` matched only the `String` argument.
  - §8 `:314`: 122 bundled Java rules. `:339`: one of them is proprietary (`java/lang/security/audit/xss/no-direct-response-writer.yaml`).
- **Design spec:**
  - §5.2 (`docs/specs/2026-09-22-semantic-maps-design.md:472-474`): Java needs fully-qualified vs imported names, overloads, and static vs instance; use typed metavariables.
  - §6.1 (`:507-509`): proposes `javap` over the JDK modules.
  - `:564`: generics match on the erased form.
  - `:693`: roadmap Phase 6 is `maps/java.yaml`.
- **Other:** `docs/BUILD.md:128` notes zero parse errors on Java. `docs/DECISIONS.md:111,124` records Java as a later language.
- **In flight:** `docs/plans/java-map/02-architecture.md` appeared during this session (it was not in the first listing). I did not read it.

**Tier:** manual (the SMTC core failed).

**Limitations:**
- As you said, SMTC is broken in this session. `smtc map` returned `ok:false`, `analysis_failed`: "workspace source parse is incomplete; source population not established". I did not run `inspect file`, `analyze architecture`, `inspect imports`, `entry-points` or `deps reverse`.
- All evidence comes from native file reads and grep. No call graph or import edges were verified, so some consumers of the listed names may be missing, especially dynamic `lg.<attr>` uses.
- I did not open `build/surface_gomod/main.go`, `tools/oracle/python/resolve.py` beyond its header, or `02-architecture.md`.

**SMTC receipt:**
- `map`: `smtc map --root <root> --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-orient-2026-09-29`. Status: run. Outer `ok:false`, error `analysis_failed`. Fidelity n/a, no ref. Interpretation: the required core is unavailable, so the verdict is FAILED. If you want an SMTC-backed rerun: `sf-smtc-doctor freshness` (the error is a workspace parse failure; the daemon was up).
