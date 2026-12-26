<!-- sf-repo-view result, 2026-11-11, HEAD 9fb65b7; manual tier (SMTC unhealthy, not run), verdict FAILED on the SMTC leg only; saved by the main agent from the returned report -->
# Repository structure: PHP map (Gate 2 grounding)

sf-repo-view, 2026-11-11, HEAD `9fb65b7` (branch `php-map`), **manual tier**.

**Verdict: FAILED (no SMTC run).** You said SMTC is unhealthy and not to call it, so the required `smtc map` was never run and no SMTC leg ran. Every answer below comes from native read-only `cat -n`, `sed -n` and `grep -n` reads at HEAD. All paths are relative to `<repo>`. Line numbers come from `cat -n` or `grep -n` output; a range is given where only a block was read. Nothing was run, nothing under `../opengrep` was read, and no file was written.

I checked the two model documents against HEAD rather than copying them. Several of their claims are now stale:
- The `lang` enum now has four values.
- `NAME_KINDS` has a `javascript` key.
- JS `BASE_SURFACE` is no longer `None`; it is the Node surface.
- `GO_RULES` filters out `$(JS_RULES)`.
- `corpus.LANGS` includes `javascript`.

---

## 1. The per-language generator contract (`build/lang/<lang>.py`)

### How a language is chosen

There is no registry. Each tool imports `lang.<doc["lang"]>`:
- `build/generate.py:92`
- `build/validate.py:35`
- `build/overlay.py:101`

`build/lang/` has no `__init__.py` (it holds only `go.py`, `python.py`, `java.py`, `javascript.py`), so a new `build/lang/php.py` is imported as `lang.php` with no further registration.

### What `generate.py` and `validate.py` read

| Name | Read at | go.py | python.py | java.py | javascript.py |
|---|---|---|---|---|---|
| `EXT` | `generate.py:201,209` | `:28` `"go"` | `:37` `"py"` | `:230` `"java"` | `:127` `"js"` |
| `EXTS` (optional) | `generate.py:199,209` | — | — | — | `:128` `("js","ts")` |
| `LANGUAGES` (optional, default `[lang]`) | `generate.py:133` | — | — | — | `:146` |
| `BASE_SURFACE` | `generate.py:97-98` | `:31` (the stdlib, for framework maps) | `:38` `None` | `:231` `None` | `:149` (the Node surface) |
| `Index(surface)` | `generate.py:99` | `:98` | `:81` | `:82` | `:374` `Index(surface, base=None)` |
| `Index.bind_entries` (optional) | `generate.py:100-102` | — | — | `:105` | `:425` |
| `VIA` (default `via`) | `generate.py:115`; `overlay.py:121` | `:193` | `:40` `("ctor","typed")` | `:235` | `:80` |
| `VIA_ENUM` | `validate.py:47-49` | `:194` | `:41` | `:236` | `:81` |
| `matching(sym, lab, idx, via)` | `generate.py:119` | `:276` | `:332` | `:653` | `:1439` |
| `fixture_items(rule_lines)` (optional) | `generate.py:150,166` | — | — | `:248` | `:142` |
| `by_name(items)` | `generate.py:158` | `:424` | `:543` | `:866` | `:1920` |
| `imports_for(sym, idx)` | `generate.py:168` | `:321` | `:410` | `:716` | `:1591` |
| `qualifier(pkg)` | `generate.py:169` | `:33` | `:53` | `:687` | `:1462` |
| `synth(sym, lab, idx, role_apis, n, via, file_imports)` | `generate.py:182` | `:331` | `:472` | `:759` | `:1805` |
| `name_hits(by, need, file_imports, body, line, idx, write)` | `generate.py:187` | `:431` | `:559` | `:874` | `:2001` |
| `WRITE_ROLES` | `generate.py:188`; `overlay.py:116` | `:198` | `:45` | `:237` | `:150` (all four are `("config","sink")`) |
| `render(imports, items, rid_by_api[, ext])` | `generate.py:202-203` | `:459` | `:581` | `:880` | `:2015` (takes `ext`) |
| `check_entries(doc, surface)` (optional) | `validate.py:63-65` | — | — | `:196` | `:2093` |
| `not_assigned(sym, labels, main)` | `overlay.py:124` (Go overlay only) | `:298` | `:349` | absent | `:1258`, a different signature `(prop, main, guard=())` |

### Other contract points

**Rule ids.** Ids are `poi-<stem or lang>-<role>-<facet>--<api>`. Outside JS, the api is encoded only by `/`→`_` and `.`→`-` (`generate.py:77-86`). JS has an injective encoder into `[A-Za-z0-9_-]` (`javascript.py:322-327`), because "the engine refuses an id holding `:`, `%` or `$`" (js-map C62; `tests/tools/test_generate_javascript.py:43-44`).

For PHP this is a design item. A superglobal id spelled with `$` (`$_GET`), a stream-URL id holding `:` (`php://input`), or a namespaced class with `\` (e.g. `Random\Randomizer`) would pass through the non-JS branch unencoded.

**Output layout:**
- rules: `rules/<map stem>/poi-<role>.yaml` (`generate.py:139-147`);
- fixtures: `tests/<stem>/generated/poi-<role>/NN.<EXT>` (`:152-205`);
- a `tricky: true` entry needs a hand-written `tests/<stem>/poi-<role>.<EXT>`, or the build exits (`:206-214`).

**JS-only branches in `generate.py`** that a later PHP framework map would need generalised:
- the stem in rule ids (`id_stem`, `generate.py:106`);
- `rule_id`'s JS encoding (`:83-85`).

### Closest model for PHP

No existing module fits PHP alone. Each of PHP's three shapes has a different precedent, read from the shape docstrings.

**Free functions by bare name (`exec(...)`) → Python's builtins.**
- A builtin's spelling is bare, with shadowing guards. It gets two branches: inside a class it excludes `from $M import N`; outside a class it also excludes a module-level `def N` (`python.py:28-31`, `_bare` `:231-237`).
- `builtins.exec` is a `function` row with `aliases=exec` (`coverage/python-api-surface.txt`, row `builtins.exec`).
- PHP's analogue of `def N` is a user function of the same name in a namespace, or a `use function`. This is inference about PHP; no probe exists.

**Methods through typed receivers → Java or Python.**
- **Java** (`java.py:8-31`):
  - typed `(S $X).m(...)` for each receiver;
  - static `T.m(...)`;
  - `var $X = new T(...)`;
  - producer chains through `returns=`;
  - holders through `type=`;
  - a type is written qualified, or simple under an import guard.

  PHP classes behave the same way. In a namespace a built-in class is written `\PDO`, or `PDO` after `use PDO;`, and an unimported simple name resolves to the current namespace. That last point is Java's shadowing limit (CLAUDE.md, Known limits Java (e)).
- **Python** (`python.py:299-325`):
  - `ctor` (`$X.m` inside `$X = C(...)`, `:312-313`);
  - `typed` (`metavariable-type`, `:314-317`);
  - typed holders (`:318`);
  - the class object (`:319`);
  - opt-in `import` (`:322-323`).

**Superglobals as variables → Python's `variable` kind.**
- It is matched bare "in every role", a read, a call and an assignment target alike (`python.py:11-12`, `:307-308`; C69).
- `os.environ` and `sys.argv` are `variable` rows with `type=` (surface rows `os.environ`, `sys.argv`).

### Which shapes are name-only and which are typed (existing languages)

**Name-only forms:**
- **Go:** `func` `q.F(...)` and `var` `q.V` (`go.py:217-220`), each under the rule's own `import "pkg"` guard (`go.py:290-293`). The opt-in `import` via matches a member by name in an importing file (`go.py:240-251`).
- **Python:** `function`, `class`, `variable` and `alias` by spelling (`:305-308`). The opt-in `import` via, never for builtins (C71, `:322`).
- **Java:** only `Object`'s final methods (`java.py:258`, `OBJECT_FINAL`).
- **JS:** the `import` form, `$X.m` in a file importing a producing module (`javascript.py:42-46`).

**Typed metavariable forms:**
- **Go:** `($X : *q.T).M(...)` (`go.py:7-10`). It works only where the type is written (ENGINE-NOTES §9, `docs/ENGINE-NOTES.md:355`).
- **Python:** `metavariable-type`, which works only on annotations (`python.py:314-317`; ENGINE-NOTES §9a `:486`).
- **Java:** `(S $X).m(...)` (`java.py:16-19`; §9b `:562`).
- **JS:** TypeScript only, `($X: T).m` (`javascript.py:47-53`).

**PHP: not measured.** `docs/ENGINE-NOTES.md` has no PHP shape section. Its sections are §9 Go, §9a Python and §9b Java (`:355`, `:486`, `:562`), and its only PHP mention is the bundled-rule count "php 61" (`:315`). Typed metavariables on PHP parameter types, a `$X` metavariable beside PHP's own `$var` syntax, and `->`/`::` member forms all need an engine probe before a `php.py` shape table can be claimed.

A name-only member form with no import guard has no PHP equivalent: built-ins need no import. This is the "untyped receivers that make every function contain a sink" case CLAUDE.md warns against.

---

## 2. The surface pipeline

### Shared file contract

`common.load_surface` (`build/common.py:120-145`) reads one TSV row per symbol: `id kind since deprecated detail`, five tab-separated fields (`:138`). `#` lines are comments.

**`# split: module`** (`:126-135`) turns the `# package <mod> <name>` lines into the module list. Ids are split on the longest declared module followed by `.` (`split_api` `:35-48`). The package lines must come before any item (`:132-133`).

Without that header the Go rule applies: the package ends at the first `.` followed by an uppercase letter after the last `/` (`:49-55`). `surface_header` returns `("module", pkgs)` or `("go", None)` (`:148-162`).

**For PHP:** ids must split as `<module>.<rest>`. PHP has no modules, so the "module" would have to be invented, e.g. the extension (`standard`, `pdo`) or a pseudo-module for superglobals and stream URLs. `coverage.py` rolls up per `sym.pkg` (`coverage.py:43-59`), so extensions would become the per-package rows.

**`since`:**
- `vkey` knows `go1.N`, `vX.Y.Z`, `mypyX.Y.Z`, `jdkN`, `nodeN` and `expressN` (`common.py:58-71`). Anything else raises `bad version`.
- A glob exclusion compares `since <= as_of` and refuses mixed formats (`excluded_by` `:200-216`).
- PHP needs a new format here, and an `as_of` pattern in the schema (§3).

### The five builders

| Builder | Raw input | Merge | `since` | `added=` / `removed=` |
|---|---|---|---|---|
| `surface_go.py` | `$GOROOT/api/go1*.txt`, parsed by `LINE` (`:29`), `parse` (`:43`); `unsafe` hand-added (`UNSAFE` `:93`) | one pass, `main` `:106` | first `go1.N` | none; the raw signature is the detail |
| `surface_python.py` | mypy's typeshed through `tools/oracle/python/resolve`; `VERSIONS` 3.10-3.15 (`:101`), details from 3.14 (`:102`) | 18 builds, `merge_versions` `:149-229` (fold `:124-146`) | `mypy<ver>` (`:50`), carried over by `--previous` (`:232-244`) | `added=3.11`, `removed=3.14` (language releases) |
| `surface_java.py` | `JavaMap.java surface --release N` for `RELEASES` 8-27 (`:51`), each under `limit.py` | `merge` `:148` | `jdk27` (`:53`), carried over by `--previous` (`:185`) | `added=9;removed=18` |
| `surface_javascript.py` | `jsmap.js surface --node N` for `LINES` 22/24/26 (`:51`) | `merge` `:135-181` | `node22`… (first line) | `removed=node26` |
| `surface_express.py` | `jsmap.js surface --express N` for `MAJORS` 4/5 (`:59`), plus a committed supplement (`read_supplement` `:110`) | `merge` `:148` | `express4`/`express5` | `removed=express5` |

Shared mechanics:
- **`--keep`:** a committed id that leaves the surface fails the build (`surface_python.py:275`, `surface_java.py:240`, `surface_javascript.py:244`).
- **Write only on success:** the file is replaced only when the builder succeeds (`Makefile:110-111`, `:120`, `--out` in `:216`).

**Binding headers that tie the surface to the oracle:**
- Python: `# typeshed-sha256:` (python surface, line 3).
- Java: `# jdk-fingerprint:` (`java.py:37`), checked by recall against the oracle's `#jdk` line (`tools/recall.py:475-487`).
- JS: `# node-runtime:` and `# typings:`, checked against `#node`/`#typings` (`recall.py:251-263`, `:488-506`).
- Express: also `# base: <file> <sha256>` (express surface, line 5).

### Detail fields

**Python** (`surface_python.py:253-259`): `;`-joined `platforms= added= removed= aliases= bases= returns= type=`.
Example: `builtins.open function mypy2.3.1 - platforms=…;aliases=open;returns=io.BufferedRandom,…`.

**Java** (`surface_java.py:55-56`): values `bases returns type`; flags `static static-mixed removal preview inherited`.
Example: `java.lang.Runtime.exec method jdk27 - returns=java.lang.Process`.

**JS** (`javascript.py:93-96`, `parse_detail` `:99`, `format_detail` `:116`):
- `VALUES` `removed bases returns type callback source`;
- `FLAGS` `callable constructible static-mixed`;
- `SPELLINGS` `global aliases`;
- `TAIL_FLAGS` `inherited deprecated`.

Express also uses `callback=` (grammar at `common.py:74-113`) and `source=supplement`.

**Go:** the raw signature (`os/exec.Command func go1 - (string, ...string) *Cmd`).

### How `coverage.py` reads the surface, and which kinds it accepts

`coverage.py` accepts any kind string:
- `dispositions` (`build/coverage.py:21-32`) classifies each symbol as mapped, excluded or unreviewed.
- `report` counts `by_kind[sym.kind]` with no list (`:42`).
- `load_surface` accepts any kind (`common.py:138-140`).
- An exclusion's `kinds:` filter compares strings (`common.py:204`).

Kinds are closed elsewhere, per language:
- the schema's exclusion `kinds` enums (§3);
- `NAME_KINDS` (`common.py:30-32`);
- `javascript.KINDS` (`:83`);
- `surface_java.KINDS` (`:54`);
- each shape builder's refusal of an unknown kind (`python.py:325`, `go.py:273`, `java.py:600`);
- `recall.forms_for` (`recall.py:103-139`).

No kind set is limited to function/class/method/field across the repo.

### Precedents for a non-symbol kind

**JS `event` (the closest to a stream URL):**
- id `Owner.event:<key>`, e.g. `http.IncomingMessage.event:data`;
- the schema's JS api pattern allows `:` and `%` (`map.schema.json:221`);
- the shape `E.$ON("key", ...)` matches a string-literal key (`javascript.py:31`);
- recall's form `event` (`recall.py:99-100`).

A stream URL is also identified by a string literal in an argument position.

**JS `skip_literal` with the oracle's `#literal` line:** the argument positions holding a string literal change what matches (`map.schema.json:367-370`; `recall.py:399-414`, `:621-628`). This is the only existing literal-argument machinery.

**Express's supplement:** names the typings lack are read from release sources, each with a pinned sha256, and become rows with `source=supplement` (`surface_express.py:28-36`, row `express.Application.del`). This is the model for PHP names no stub file declares: stream wrappers, `php://` targets, and constructs (`eval`, `include`, backticks, `echo`, `exit`).

**Go `type` kind with the `decl` and `lit` forms** (`go.py` shapes `:260-271`; `recall.py:135-138`): a kind whose use is not a call.

---

## 3. Schema and validation

### `schema/map.schema.json`, per language

- **`lang` enum** `["go","python","java","javascript"]` (`:14-22`). A `php` map is rejected until `php` is added.
- **`allOf`**, one `if lang == X` branch per language:
  - **Python** `:41-98`: api pattern `:55`; forbids `differs` and `skip_literal` (`:58-71`); `as_of` `^mypy…` (`:78`); kinds `function class variable alias method attribute property` (`:80-91`).
  - **Java** `:99-148`: api pattern allows `$` (`:113`); forbids `skip_literal`; `as_of` `^jdk\d+$` (`:127`); kinds (`:129-141`).
  - **Go** `:149-205`: api pattern `:163`; forbids `differs` and `skip_literal`; `as_of` `:186`; kinds `func method field type imethod var` (`:188-198`).
  - **JS** `:206-251`: api pattern allows `/`, `$`, `:`, `%` (`:221`); `as_of` `^(node|express)[0-9]+$` (`:231`); kinds `function class interface method property variable event` (`:235-243`).
- **A lang with no branch** gets no api, `as_of` or kinds constraint. It would also be allowed `differs` and `skip_literal`, since only the other branches forbid them. That is inferred from the branch structure.
- **`via` enum** `typed|var|ctor|import` (`:327-339`). The per-language subset is `VIA_ENUM` (`validate.py:47-49`).
- **`differs`** is documented as Java/JS only (`:356-360`). **`skip_literal`** is JS only (`:367-370`). **`as_of`**'s format is per language (`:441-443`).

### `build/validate.py`

It is generic apart from:
- `lg.VIA_ENUM` (`:47-49`);
- the optional `check_entries` hook (`:63-65`);
- `cross_surface`, which runs only when `doc["lang"] == "javascript"` and the map is over a non-base surface (`:66-67`). It hard-codes `NODE_MAP = maps/javascript.yaml` (`:88`) and calls `lg.Index(surface, base)` and `lg.parse_detail` (`:104-107`).

Exclusion globs use `glob_covers` with the split modules (`:69-83`).

### `schema/roles.yaml`

The vocabulary is closed. A facet added after the first map needs two languages exhibiting it, and `role` stays at eight (`:8-14`). The facets PHP would use exist:

| Role | Facets |
|---|---|
| source | `http-request` `:24`, `cli-arg` `:25`, `env` `:26`, `file-read` `:27`, `network` `:28`, `ipc` `:29`, `database` `:30`, `deserialized` `:31` |
| sink | `process-exec` `:37`, `sql` `:38`, `file-write` `:39`, `file-read` `:40`, `net-outbound` `:41`, `deserialize` `:42`, `template-render` `:43`, `html-render` `:44`, `log-write` `:45`, `redirect` `:46`, `reflection` `:47`, `code-eval` `:48` |
| sanitizer | `escape-html` `:54`, `escape-sql` `:55`, `path-normalize` `:56`, `allowlist` `:57`, `type-coerce` `:58`, `encode-url` `:59` |
| config | `tls` `:104`, `cors` `:105`, `cookie` `:106`, `header` `:107`, `permission` `:108` |

**Missing facets:** there is no `file-include` facet. The precedents put module loading under `sink/code-eval`:
- `importlib.import_module` (`maps/python.yaml:968`);
- `globalThis.require` with `skip_literal: [0]` (`maps/javascript.yaml:648`);
- `builtins.eval` and `builtins.exec` (`maps/python.yaml:256-257`);
- `globalThis.eval` (`maps/javascript.yaml:642`).

There is no LDAP, XPath, mail-header or variable-overwrite facet either. The Java precedents are LDAP `DirContext.search` → `sink/net-outbound` (`maps/java.yaml:1353`) and `XPath.evaluate` → `sink/deserialize` (`maps/java.yaml:1673`).

So no PHP construct named in Gate 1 strictly needs a new facet. Whether `include` or `require` deserves its own facet is a design question, and under `roles.yaml:9-12` it would need a second language.

---

## 4. Oracle, recall and overlay

### Existing oracle line formats

**Go** (`tools/oracle/go/main.go:10-30`):
- sites `symbol form file line`, with forms `call ref write key lit decl`;
- `#file - <file> 1`;
- `#call <callee file>:<line> <caller file> <caller line>` (`:347`, `:387`);
- `#fact <ident|field|method> <pkgdir or file.go> <name> <owner,…>` (`:425`, `:540`).

**Python** (`tools/oracle/python/oracle.py:14-49`):
- sites with forms `call write ref value`;
- `#file`;
- `#count <category> <file> <line>`.

**JS** (`tools/oracle/javascript/jsmap.js:26-78`):
- `#node` and `#typings` first, then sites with forms `call new read write event`;
- `#file`, `#framework <id> <file> <line>`, `#unresolved`;
- `#literal <id> <file> <line> <i,…>`;
- `#fact <receiver|call> <file> <name> <id,…>`;
- `#count`;
- an optional fifth column `shape=` on Express sites.

### What `tools/recall.py` does with a new `lang: php`

**Branches** (`:359-363`):
- `java` and `js` are both False;
- **`closed = lang in ("python","java","javascript")` is False** (`:362`);
- `categories = COUNTED` (Python's set, `:73-74`).

**Accepted `#` tags** for a lang other than Java and JS: only `#file` and `#count` (`:381-382`). `#call` and `#fact` are skipped (`:397-398`). Any other `#` tag (`#framework`, `#literal`, `#node`, `#typings`, `#jdk`) or a fifth column exits 2 as malformed (`:416-426`).

**Line shape:** exactly 4 tab-separated columns, with the line number in ASCII digits (`:422-426`). Lines are read with universal newlines. The CR refusal applies only to Java and JS (`:392-396`).

**`#count`:** the category must be in `COUNTED` (`any unchecked not-in-surface shadowed removed-module dunder private-name ambiguous refused-path`), or the run exits 2 (`:424`). A non-zero `#count not-in-surface` exits 3 (`:505-511`).

**Not closed:** because `closed` is False, a site id missing from the surface is stored and never read, with no error (`:468-474`). A PHP oracle that wants fail-closed behaviour must either report such uses as `#count not-in-surface` or have `php` added to `closed`.

**Which form each kind wants** (`forms_for`, falling to the Go/Python cascade at `:120-139`):

| Kind | Forms |
|---|---|
| `func`, `method`, `imethod` | `call` |
| `function`, `class` | `call` (a class `new` must be printed as `call`) |
| `variable`, `alias` | `ref` and `call`, plus `write` in config or sink (Python's `WRITE_ROLES`, imported at `:69`) |
| `attribute`, `property` | `ref`, plus `write` |
| `field` | `write`/`key` or `ref` |
| any other kind | `call`, unless the detail starts with `struct`/`func(` |

So a new kind such as a stream URL or a construct is scored as `call` sites unless `forms_for` gets a `php` branch. Function values are `ref`/`value` sites of a `func`, `method` or `function` kind (`:630-631`).

**Scoping:**
- Points count only in files the oracle listed with `#file` (`:452-453`, `:574`). The paths must equal feed's corpus-relative `where.file` (`tools/feed.py:293-295`).
- Test-flagged records are dropped (`:574`).
- `--scan` sets apart files the engine never read (`:556-563`).

**Credit:** a site is covered by a point of the same api, or of its name group, in the same file with `start <= line <= end` (`:586-635`). The hierarchy credit is Java and JS only (`:588-608`).

**Overlay flags:**
- `--map-only` drops `origin: overlay` records (`:576-577`).
- `--overlay` checks the overlay's `# tsv-sha256:` against the TSV (`:343-352`, `overlay_tsv_sha256` `:238-249`). This check is language-generic.

### How an overlay is chosen per language

There is no dispatch in code. The Makefile recipe picks the overlay:
- `regress-go` runs `build/overlay.py --root … <tsv> $(GO_MAPS)` (`Makefile:295`).
- `regress-javascript` runs `build/overlay_javascript.py` once per JS map whose corpus list holds the corpus, with `--base` for a non-Node surface (`Makefile:471-476`).
- `regress-python` (`:308-335`) and `regress-java` (`:354-393`) build no overlay; Java runs recall `--map-only` (`:386`).

### Neither overlay builder runs unchanged for PHP

**`build/overlay.py` is Go-shaped:**
- facts are `#fact <ident|field|method> <pkgdir|*.go> <name> <owners>` (`:33`, `:36-45`);
- `scope()` writes `/<dir>/*.go` and treats only a `.go` suffix as a file fact (`:76-90`);
- only kinds `method imethod field` (`:109`);
- branch shapes `$N.M`, `$X.$F.M`, `$X.$M(...).M`, in Go syntax (`:48-61`);
- it needs `lg.not_assigned(sym, lab, main)` (`:124`).

**`build/overlay_javascript.py` is JS-bound:**
- it imports `lang.javascript` and uses its `receiver_forms`, `IDENT` and `RESERVED` (`:58-61`, `:100-110`), and `rule_id("javascript", …)` (`:245`).

Its per-file model is the closer fit for PHP, which has no packages:
- `#fact <receiver|call> <file> <name> <ids>`;
- each fact's file must have a `#file` line;
- one rule per (file, entry), scoped by `paths:`;
- `overlay: true` plus `overlay_file`;
- a `# tsv-sha256:` header;
- exit 2 on a forged line (`:1-54`, `read_facts` `:75-97`).

Feed's `overlay_file` drop (`feed.py:296-300`) and its overlay-versus-map dedupe (`feed.py:385`, `:395-399`) are generic.

### What a PHPStan oracle must emit for `recall.py` and an overlay to work unchanged

1. Sites `<id>\t<form>\t<file>\t<line>`, with the form per kind as in the table above (`new` printed as `call`).
2. One `#file\t-\t<file>\t1` per analysed file, with corpus-relative paths.
3. `#count\t<category>\t<file>\t<line>`, only with `COUNTED` categories. `refused-path` comes from `corpus.py files` and is appended by the Makefile (`tools/corpus.py:296-297`; `Makefile:326`, `:381`).
4. Any number of `#fact` and `#call` lines, which recall ignores.

With no change to `recall.py`, there is:
- no binding-header check (no `#jdk`/`#node` equivalent);
- no closed-surface check;
- no `#literal` handling for stream-URL literals.

Each of these needs a `php` branch at `recall.py:359-363`, `:381-382` and `:103-139`. The overlay needs a new builder either way.

---

## 5. Corpora and dependencies

### `corpus.yaml` (`:1-74`)

**Entry fields:** `name`, `repo` (https), `commit` (40 hex), `langs`, optional `paths` and `exclude` (globs relative to the corpus), and an optional `express` (4 or 5).

**Current corpora:**
- Go: caddy, filebrowser, gotify, memos, shiori;
- Python: jinja, pip, borg;
- Java: stapler, remoting;
- JS: pm2, verdaccio, growthbook.

### `tools/corpus.py`

It is the only reader of `corpus.yaml` (`:18-19`).

**Validation:**
- `Corpus` namedtuple (`:28`);
- `NAME` and `SHA` regexes (`:30-31`);
- `LANGS = ("go","python","java","javascript")` (`:32`); `load` refuses other langs (`:66-68`);
- `EXPRESS_MAJORS` (`:33`).

**Subcommands:**
- **`verify`:** the corpus must be at its pin, with a clean tree, not a symlink, with skip-worktree and assume-unchanged entries refused (`:121-140`).
- **`files`:**
  - `extension(c)` needs exactly one lang with an `EXT` entry (`:159-165`; the message hard-codes "python, java or javascript");
  - `EXT = {"python": (".py",), "java": (".java",), "javascript": (8 extensions)}` (`:35-36`), `DECLARATION` (`:37`);
  - `files()` lists `git ls-files` at the pin and refuses symlinks, gitlinks, unprintable names and blobs that differ from the index (`:177-214`);
  - refused paths become `#count refused-path` lines (`:283-302`).
- **`express`:** checks a per-corpus field against the reviewed lock (`:85-111`, `:262-276`). This is the precedent for any per-corpus framework field.
- **`fetch`:** `git clone --no-recurse-submodules`, checkout of the pin, then verify (`:217-234`).

`tools/fetch-corpus.sh` only execs `corpus.py fetch` under `.venv` (`:7-8`).

### The dependency-lock pattern

**Java:**
- Lock line: `<group> <artifact> <version> <classifier|-> <host> <sha256>`, from two allowed https hosts (`tools/javadeps.py:17-22`, `ALLOWED` `:26`).
- Subcommands `check-lock`, `fetch`, `verify` (prints the classpath) and `digest` (`:4-15`).
- Locks are made by `tools/oracle/java/deps/make-lock.sh`, which runs Maven inside a digest-pinned podman image, once per pin (`:1-30`).
- Locks: `tools/oracle/java/deps/{remoting,stapler}.lock`.

**JS:**
- Lock line: `<name> <version> <url> <sha512 integrity>` (`tools/jsdeps.py:21-30`).
- No package manager and no package code runs (`:1-4`).
- Tool-pinned names are refused (`TOOL_NAMES`, `PINNED_CLOSURE` `:55-59`).
- `fetch` extracts with no links and no exec bits, writes a `.manifest`, and replaces the tree only on full success. `verify` checks every file against the manifest (`:5-20`).
- Locks are made by `tools/oracle/javascript/deps/make-lock.py npm|pnpm|npm-resolve` from the corpus's own lock file (`:1-35`).
- An optional `tools/oracle/javascript/paths/<corpus>.json` (`Makefile:463`).

### Where a Composer-lock equivalent plugs in

1. A reviewed `tools/oracle/php/deps/<corpus>.lock`, in a line format a new `tools/phpdeps.py` defines. It would offer `check-lock`, `fetch` (https from allowed hosts, hash-checked, no scripts), `verify` and `digest`, following `jsdeps.py`/`javadeps.py`. It would refuse names the PHPStan tool pins, as `TOOL_NAMES` does.
2. A `make-lock` script run by hand once per pin from the corpus's `composer.lock`, like `make-lock.py`'s `npm`/`pnpm` modes.
3. A `php-deps` Makefile target looping the corpus list: check-lock → fetch → verify (pattern `Makefile:199-205`; not `:141`, which hard-codes `remoting stapler`).
4. In `regress-php`:
   - a digest before and after, under an EXIT trap (`Makefile:360-364` Java, `:442-446` JS);
   - a per-corpus `verify` before the oracle (`:370`, `:462`).
5. A `.gitignore` entry for the deps directory (`.gitignore:10-15`).
6. A pinned interpreter and tool package, as for node and npm and as for the JDK:
   - node and npm: `NODE_BIN`, `NPM_VERSION` checked before use (`Makefile:155-171`), `npm ci --ignore-scripts` from a committed `package-lock.json` (`make js-tool`);
   - the JDK: `JAVA_HOME` and `JAVA_FINGERPRINT` (`:34-38`).

   For PHP that means a pinned `php` binary and PHPStan installed from a committed `composer.lock` without scripts or plugins. This is inferred; no PHP tooling exists in the repo.

Not measured here: whether `composer.lock` `dist` entries carry a usable hash, or only a URL, for a fetch-and-verify step.

---

## 6. Scanning and tests

### `tools/scan.sh`

- **Engine:** `$OPENGREP_BIN`, else `engine.yaml` `bin:`, else PATH (`tools/_common.sh:8-18`).
- **Fixed taint flags:** `--taint-interfile --taint-interfile-depth=$DEPTH(-1) --taint-intrafile --dataflow-traces --output-enclosing-context` (`:20-22`).
- **`SCAN_FILES=<list>`** scans exactly the listed files, JSON only, with **`--timeout 0`** (`:32-46`, `:42`).
- **Without `SCAN_FILES`**, it scans the whole target to JSON, SARIF and Markdown, with no `--timeout 0` (`:49-79`).
- There are **no per-language flags**. A PHP regress would pass `SCAN_FILES` like the Python, Java and JS recipes (`Makefile:327`, `:382`, `:479`).

### `tools/test-rules.sh`

- It finds every `rules/**/*.yaml` (`:41`).
- The language is the rule's directory name (`:18`). Fixtures are `tests/<dir>/<base>.*` (no `.fixed.`) and `tests/<dir>/generated/<base>/*` (`:21-23`).
- Each run is `--test --timeout 0` under `limit.py --seconds $RULE_TEST_SECONDS` (default 600). A timeout is a FAIL (`:14`, `:29-33`).
- Every rule id needs a `ruleid:` line somewhere in `tests/` (`:45-51`), and the script exits 2 on zero pairs (`:54-57`).
- So `rules/php/` and `tests/php/` are picked up with no change.

### `tools/feed.py`

**Test-path flags** (`is_test` `:101-115`):
- JS extensions (`JS_EXT` `:97`): `__tests__/`, `test/`, `tests/`, `*.test.*`, `*.spec.*`;
- `.py`: `test_*`, `*_test.py`, `conftest.py`, `/tests/`, `/testing/`;
- `.java`: `/src/test/`;
- **anything else falls to the Go rule** (`_test.go`, `/testdata/`). So no `.php` file would be flagged as a test.

**Anchors** (`:312-332`):
- JS needs `--anchors` (`:313-323`);
- Go: a `$F` declaration or a package var (`:325-328`);
- `.py` top level is anchored to `<module>` at line 1 (`:329-330`);
- **otherwise `scope = "package"` with no function** (`:331-332`);
- Java gets a type anchor (`:333-345`).

`compose.load` drops records with no `function` (`tools/compose.py:56`). So PHP points in top-level script code would vanish from every composition unless PHP gets a `<module>`-style branch like Python's.

Records carry `origin: overlay|map` (`:385`).

### `tools/floor.py`

- The grep mode is generic: `--marker` (a grep BRE), `--ext` (repeatable), `--comment`, `--next-line` or `--same-line`, `--files`, `--label`, `--allow-empty` (`:16-24`, args `:138-157`).
- The defaults are Go's: marker `nolint:.*gosec` (`:40`), ext `.go` (`:166`), label `gosec-reviewed` (`:178`).
- Java's span mode is `--spans`/`--keys` (`:26-36`).

**Per-language marker settings (Makefile):**
- Go: the defaults, run only when markers exist (`:303`).
- Python: `#\s*nosec`, `--same-line` (`:333`).
- Java: spans (`:391`).
- JS: `JS_FLOOR_MARKER` over `JS_FLOOR_EXT`, both `--same-line` and `--next-line` (`:431-432`, `:498-500`).

A PHP floor marker (Gate 1 C8) would follow the JS form with `--ext .php`, plus whichever comment prefixes the marker uses.

### `tools/limit.py`

Generic: `--seconds N [--mem-mb M] -- cmd`. Exit 124 on timeout, the process group is killed, and `--mem-mb` is not enforced on macOS (`:1-11`).

### `tools/compose.py`

- Joins points on `(file, function, function_line, function_column)` (`:12-14`, `:64-73`).
- External sources are `http-request cli-arg env ipc` (`:48`).
- `source-sink-calls` reads only the Go oracle's `#call` lines (`:116-124`).
- `--by-origin` matches stems from **`map_stems`, which hard-codes `{"go","python","java","javascript"}`** and adds each JS map's stem (`:166-175`, `:169`).
- `shown()` escapes JS paths only (`:208-211`).

---

## 7. The Makefile

**Map selection** is by each map's `lang:` line:
- `GO_MAPS` `^lang: go` (`:26`);
- `PY_MAPS` `^lang: python` (`:27`);
- `JAVA_MAPS` `^lang: java$` (`:28`);
- `JS_MAPS` `^lang: javascript$` (`:29`).

**Generic targets** (they loop over every `maps/*.yaml`):
- `check: validate drift unit test` (`:48`);
- `validate` (`:56-58`), `fmt` (`:60-61`), `drift` (`:63-65`);
- `unit`, which discovers every `tests/tools/test_*.py` (`:69-70`);
- `test` → `test-rules.sh` (`:72-73`);
- `generate` (`:93-95`).

**Per-language targets:**

| Language | Surface | Tool / deps | Tests | Regress |
|---|---|---|---|---|
| Go | `surface` `:97-99`, `surface-ext` `:234-240` | — | — | `regress-go` `:286-306` (`GO_CORPORA` `:254`, `ORACLE_EXT` `:260`) |
| Python | `surface-python` `:108-112` | `oracle-venv` `:84-87` | `oracle-test` `:89-91` (`ORACLE_REQUIRED=1`) | `regress-python` `:308-335` (`PY_CORPORA` `:271`; scans `rules/python` at `:327`) |
| Java | `surface-java` `:119-120`, `java-fingerprint` `:123-124` | `java-deps` `:140-146` (**hard-codes `remoting stapler`**, `:141`) | `java-test` `:131-133` (`JAVA_TEST_MODULES` `:129`, `JAVA_REQUIRED=1`) | `regress-java` `:354-393` (`JAVA_CORPORA` `:350`; `rules/java` at `:382`) |
| JS | `surface-javascript` `:215-217`, `surface-express` `:228-231` | `js-tool` `:161-171`, `js-deps` `:199-205` | `js-test` `:180-185` (`JS_TEST_MODULES` `:177`, `JS_SHARED_TESTS` `:178`, `JS_REQUIRED=1`) | `regress-javascript` `:434-512` (`JS_CORPORA_*` `:422-424`, `JS_RULES` `:425`), `feasibility-express` `:560-623` |

**Aggregates and shared variables:**
- `regress: regress-go regress-python regress-java regress-javascript` (`:284`).
- `.PHONY` lists every target by name (`:46`). The header comment lists them too (`:4-21`).
- Shared limits: `FILES_SECONDS`, `ORACLE_SECONDS`, `SCAN_SECONDS` (`:274-276`); per-corpus `SCAN_SECONDS_<corpus>` (`:279`); `LIMIT_MEM_MB`, `LIMIT`, `CORPUS` (`:280-282`).
- `clean` removes `.venv`, `.venv-oracle` and `scan-results` (`:337-338`).

**The CI contract.** `make check` requires no language toolchain itself. The `*_REQUIRED` variables are read by test modules to turn a skip into an error, e.g. `tests/tools/test_jsmap.py:30-31`, `test_lang_java.py:36-37`, `test_regress.py:24`. Witnesses have run `JS_REQUIRED=1 make check` since js-map C142 (`docs/TOOLING.md:24`).

**A trap for PHP:** `GO_RULES = $(filter-out $(JS_RULES),$(wildcard rules/*))` (`:258`). A new `rules/php/` would be swept into every Go scan (`:296`) unless it is filtered out too.

---

## 8. The cross-check tools

### `docs/plans/js-map/evidence/crosscheck-javascript.py`

It reads the working tree with `rglob` (`js_rules` `:129-169`, `:137`). There is no hardened git read.

**Reusable for PHP:**
- `SKIP` (pattern text only, `:78`) and `strings()` (`:98-108`);
- `NoAliasLoader` (`:119-126`), with `AliasRefused` and `TooDeep` (`:111-116`);
- `alternation`/`regex_values` (`:274-300`), which turn a plain `metavariable-regex` alternation such as `^(exec|system|passthru)$` into values;
- `MAX_READINGS` and `expand` (`:304-325`).

**JS-specific:**
- the language filter `JS_LANGS` (`:76`);
- the module and binding regexes `MODULE`, `REQUIRE`, `BIND_*`, `NAMED_*` (`:83-89`);
- the JS `CHAIN`/`AFTER_CALL` readers (`:91-93`);
- `Resolver` (`:182`).

### `docs/plans/express-map/evidence/crosscheck-express.py`

It loads the JS module by path (`:100-104`) and uses `js.NoAliasLoader` (`:290`).

**Reusable as is, the hardened pinned-commit read:**
- `git()` (`:148-210`) runs with a five-key environment (`GIT_CONFIG_NOSYSTEM=1`, an empty `GIT_CONFIG_GLOBAL`/`HOME`, `GIT_NO_LAZY_FETCH=1`, an empty `GIT_ALLOW_PROTOCOL`), with `-c protocol.allow=never --no-pager --no-replace-objects`. Output is read through a bounded pipe and git is killed past a bound.
- `pinned_blobs()` (`:213-280`):
  - checks that the SHA is 40 hex and is a commit, and that the path is the repository's top level;
  - runs `ls-tree -r -z` with entry and record caps;
  - requires paths to fullmatch `[A-Za-z0-9._/-]+`;
  - sums `cat-file -s` sizes before any read;
  - checks each blob's size and that it re-hashes to its id.
- The caps (`:113-119`): `MAX_BLOB` 1,000,000, `MAX_ENTRIES` 500, `MAX_TOTAL` 10,000,000, `MAX_RULE_TEXT` 65,536, `MAX_RECORD` 4,096, `MAX_GIT_OUT` 65,536, `MAX_ERR` 4,096.
- The exceptions `Refused`, `Unsafe` and `Over` (`:132-145`).

The only parameters to change are `EXPRESS_DIR = "javascript/express"` and `NAMED` (`:110-112`). A PHP run would point them at `php/lang` (Gate 1). Its file list and rule-count caps would need re-measuring.

**Express-specific:**
- `MODULE`, `ARITY` and the `FUNCTION`/`ARROW`/`PARAM` handler binding (`:122-129`);
- `rules_of`'s JS-language filter (`:283-…`).

### The name reader for PHP

The closer model is Java's `crosscheck-java.py`:
- `QUALIFIED`, `TYPED` `(X $V)`, `NEW` `new X(`, `STATIC` `X.m` and `MEMBER` `$X.m(` regexes (`:51-55`);
- the buckets `unique-jdk ambiguous absent constant member-only` (`:45`).

PHP would need `->`/`::` and bare-call forms (`exec(`). This is inferred; there is no PHP reader.

Tests exist per tool (`tests/tools/test_crosscheck_{java,javascript,express}.py`). CLAUDE.md carries the Express hardening limits, including "no `GIT_CONFIG_NOSYSTEM` test" (Known limits Express (h)).

---

## 9. Every place that hard-codes the supported languages

**Schema and build:**
1. `schema/map.schema.json:14-22`: the `lang` enum. Also `:40-251`: one `allOf` branch per language (api pattern, `as_of`, exclusion kinds, and the `differs`/`skip_literal` bans).
2. `build/common.py:30-32`: `NAME_KINDS` dict keyed by lang. A `KeyError` is raised only for a `via: import` entry (`:228`).
3. `build/common.py:58-71`: the `vkey` version formats (`go v mypy jdk node express`).
4. `build/generate.py:83-86`: JS-only `rule_id` encoding. `:106`: JS-only `id_stem`.
5. `build/validate.py:66-67`: JS-only `cross_surface`. `:88`: `NODE_MAP = maps/javascript.yaml`.
6. `build/overlay.py:81-90`: the `.go` scope. `:109`: Go/Python member kinds.
7. `build/overlay_javascript.py:61`, `:245`: JS-bound.

**Tools:**

8. `tools/recall.py`:
   - `:69`: imports `lang.python.WRITE_ROLES`;
   - `:73-96`: per-language `COUNTED*` sets;
   - `:99-100`: `JS_KIND_FORMS`;
   - `:103-139`: `forms_for` branches on `javascript`/`java`, with Go/Python kind names;
   - `:218`, `:225`: `JS_EXT`;
   - `:360-363`: `java`, `js`, `closed = lang in ("python","java","javascript")`, `categories`;
   - `:381-382`: the tags per language;
   - `:392-396`: Java/JS-only newline and CR handling;
   - `:475-506`: the Java and JS binding checks;
   - `:588-608`: the Java and JS hierarchy credit.
9. `tools/feed.py:97-115`: `is_test` by extension (`JS_EXT`, `.py`, `.java`, else Go). `:256`, `:313-345`: anchors by `.java`/JS/`.go`/`.py`.
10. `tools/compose.py:42`: `JS_EXT` import. `:169`: `stems = {"go","python","java","javascript"}`. `:211`: JS-only `shown`.
11. `tools/corpus.py:32`: `LANGS`. `:35-37`: `EXT` and `DECLARATION`. `:159-165`: `extension()` and its message. `:6-11`: the docstring.
12. `tools/floor.py:40`, `:166`, `:178`: the Go defaults (PHP passes flags, so no edit is needed).

**Makefile:**

13. `:26-29`: one `*_MAPS` per language.
14. `:46`: `.PHONY`. `:4-21`: header help.
15. `:258`: `GO_RULES` filter-out (it must also exclude `rules/php`).
16. `:284`: the `regress` list.
17. `:141`: `java-deps` hard-codes `remoting stapler`.
18. `:129`, `:177-178`: per-language test-module lists.
19. `:327`, `:382`, `:425`: per-recipe rules directories.
20. `:303`, `:333`, `:391`, `:431-432`: per-language floor flags.

**Other:**

21. `.gitignore:9-15`: per-language tool and deps directories.
22. Cross-check scripts: `crosscheck-javascript.py:76` `JS_LANGS`; `crosscheck-express.py:110-112` `EXPRESS_DIR`/`NAMED`; `crosscheck-java.py` (Java only).

**Tests that enumerate languages:**

23. `tests/tools/test_common.py:70-82`, `:135`: `vkey` formats. `:86`, `:162`: `NAME_KINDS` values.
24. `tests/tools/test_validate.py:201`: picks the JS schema branch. `:214-238`: loops over `go`/`python`/`java` for the `differs`/`skip_literal` bans. A `php` row would join these if PHP also bans them.
25. `tests/tools/test_corpus.py:238-268`: `langs` and the `files` refusal cases (`["go"]`, `["python","java"]`, `["rust"]`).
26. `tests/tools/test_generate_javascript.py:36-40`: Go/Python/Java rule-id cases. `:43-44`: the C62 id-character rule.
27. `tests/tools/test_recall.py:474-482`: `forms_for` per language.
28. `tests/tools/test_feed.py:659-692`: the by-origin stems.

**Docs to update** (not code): the CLAUDE.md layout and Makefile lists, the `docs/TOOLING.md` regress and test rows (`:12-28`), and `docs/BASELINES.md`.

---

**Tier:** manual. Every claim is from reading files at HEAD.

**Limitations:**
- No SMTC leg ran, by your instruction. Nothing was run: no make, no tests, no scans, no oracle.
- The PHP engine behaviour is unmeasured: typed metavariables, `$X` against PHP variables, `->`/`::` forms, the extensions the engine reads, and the rule-id characters for `\`.
- The rule-id restriction on `$`, `:` and `%` is cited from js-map C62 via a test docstring, not re-probed.
- The `php/lang` bundled rules under `../opengrep` were not read, as you required.
- Composer's lock hash fields are not checked.
- Line numbers of the form `:a-b` are block ranges read from `cat -n`. Single numbers are grep-exact.

**SMTC receipt:**
- `smtc map --root <repo> --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-repo-view-2026-11-11`: refused (not run; caller constraint "SMTC is unhealthy"), no output. `proposedNext: sf-smtc-doctor health`.
- `inspect file`, `analyze architecture`, `inspect imports`, `analyze entry-points`, `deps reverse`: not run (fallback to manual reads).

Key files:
- `<repo>/build/generate.py`
- `<repo>/build/common.py`
- `<repo>/build/validate.py`
- `<repo>/build/coverage.py`
- `<repo>/build/lang/python.py`
- `<repo>/build/lang/java.py`
- `<repo>/build/overlay.py`
- `<repo>/build/overlay_javascript.py`
- `<repo>/build/surface_express.py`
- `<repo>/schema/map.schema.json`
- `<repo>/schema/roles.yaml`
- `<repo>/tools/recall.py`
- `<repo>/tools/feed.py`
- `<repo>/tools/compose.py`
- `<repo>/tools/corpus.py`
- `<repo>/tools/jsdeps.py`
- `<repo>/tools/javadeps.py`
- `<repo>/Makefile`
- `<repo>/docs/plans/express-map/evidence/crosscheck-express.py`
- `<repo>/docs/plans/js-map/evidence/crosscheck-javascript.py`
