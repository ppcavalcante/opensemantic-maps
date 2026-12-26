# Feasibility 1: can pattern rules reach 90% recall on pip and borg? (slice 5; C20, C51, C53)

Branch `python-map`, base `3a34a07`. Evidence only: no product file changed. Revision 1 answers the red-team review (NEEDS REVISION) of the first draft.

## Read this first: what the verdict is, and what it is not

The product bar, `01-product.md:17`:

> Recall of at least 90% on each of two real Python projects, each measured and reported on its own, measured against an exact, independent ground truth: the share of every real use of a **mapped** standard-library item in those projects that the map finds.

`tools/recall.py` (L90–110) scores only `doc["entries"]`, the items the map maps. This slice does not measure that. It applies C53(2), which fixes a **worst-case stand-in** for the entry set: every `method`, `attribute` and `property` item of the surface; this slice also counts every module-level item. red-team-4.md L43 gives that entry set as "for example", not as the product's.

```
Verdict: STOP
```

`Verdict: STOP` is the C53(3) rule applied to C53(2)'s worst-case entry set. **It is not a measurement of the product bar.** No map exists yet, so no measurement of the product bar is possible at this point. The sensitivity section shows how far the figure moves when the entry set shrinks towards what a security map would plausibly contain. The "Ways forward" section sets out the options.

Rule applied (C53(3)): `GO` only if the `ctor`+`typed`+`import` ceiling is ≥ 90% on BOTH pip and borg, where `import` counts only names whose corpus precision is ≥ 90% wherever they have ≥ 10 points (C48). The figure the verdict is computed on uses recall's forms (Step 3). The same rule on the three other headline figures also gives STOP.

### Headline (C53(2) worst-case entry set; the verdict figure is in bold)

| figure | pip ctor+typed | pip +import | pip rows | borg ctor+typed | borg +import | borg rows |
|---|---:|---:|---:|---:|---:|---:|
| **recall forms (forms_for), oracle as committed** | 64.6% | **69.7%** | 5,309 | 65.6% | **69.2%** | 5,746 |
| recall forms, f-string phantom rows removed | 77.4% | 82.8% | 4,434 | 81.8% | 85.8% | 4,611 |
| straight (every oracle id row), oracle as committed | 67.7% | 72.3% | 5,831 | 69.3% | 72.7% | 6,466 |
| straight, f-string phantom rows removed | 79.6% | 84.5% | 4,956 | 84.1% | 87.7% | 5,331 |

- "Recall forms" applies the approved Python `forms_for` (03-program-design.md L356–360): `call` rows for function, class and method; `ref` rows for variable, alias, attribute and property. `value` and `write` rows, and rows whose form does not match, leave both the numerator and the denominator. That drops pip 522 rows (470 `class value`, such as base classes, `except` clauses, `type=str` and `isinstance(x, str)`) and borg 720 (642 `class value`, 47 `attribute write`). The alias kind is included per the design text; the review's list named only variable, attribute and property.
- "Phantom rows removed": the oracle's f-string rows are taken out (see "The oracle defect").
- **Every figure here is an upper bound.** Module-level reach is assumed, not measured per id. The approved FQN `typed` shape misses builtins, generic, union, string and `Optional` annotations (T7 B1, B3, B6–B9). Counting those as misses gives recall forms with phantoms removed: pip **77.0%**, borg **85.1%**.

The red-team's cross-check figures all reproduce:
- +import 82.8% / 85.8% (recall forms, phantom rows removed);
- the old sensitivity (a), builtins members removed, with recall forms: 94.4% / 95.5%;
- the new (a): 92.7% / 93.1% straight and 92.4% / 92.6% with recall forms;
- security members only, pip 77.3%, with `logging.Logger` 91 rows as the top shortfall;
- f-string rows the ast filter cannot remove: 6 / 20;
- phantom `join` rows counted as reached: 30 / 21;
- option B (literal receivers): pip 87.6% (straight) and 86.2% (recall forms).

The one difference is the count of annotated non-builtins pip rows missed by the typed shape: 23 here against the red-team's 22. All 23 are listed in Step 3.

What decides it: `builtins` members (`str`, `list`, `dict`, `set`, `bytes` methods). They are 1,865 of pip's 5,831 id rows (32%) and 1,815 of borg's 6,466 (28%).
- pip: 1,333 of the 1,867 builtins receiver-form rows (71%) are `local-other`.
- borg: 1,549 of 1,815 (85%) are `local-other`.

Only the opt-in `import` shape reaches that form, and only when the row is guarded: pip 90 of 1,333, borg 96 of 1,549.

Per C52 and 00-status.md, the plan halts here and Gate 1 reopens with the user.

## Commands (every number below comes from one of these)

The whole computation, re-runnable:
```
.venv-oracle/bin/python docs/plans/python-map/evidence/feasibility.py --fresh   # 83.6 s real (/usr/bin/time -p), exit 1: the two T7 decoy lines, see T7
.venv-oracle/bin/python docs/plans/python-map/evidence/feasibility.py           # about 9 s from the scratch cache
```
The steps the script runs, each as an argv list with no shell:
```
.venv/bin/python tools/corpus.py verify pip        -> 0     (and borg -> 0)
.venv/bin/python tools/corpus.py files pip --refused <scratch>/pip.refused > <scratch>/pip.files   -> 163 files, 0 refused (borg: 108, 0)
.venv/bin/python tools/limit.py --seconds 1800 -- .venv-oracle/bin/python tools/oracle/python/oracle.py \
    --root corpus/<c> --files <scratch>/<c>.files --platform <linux|win32|darwin> \
    --receiver-forms <scratch>/oracle/<c>.<p>.forms.tsv > <scratch>/oracle/<c>.<p>.tsv         # 11-13 s each, all exit 0
LC_ALL=C sort -u <scratch>/oracle/<c>.{linux,win32,darwin}.tsv        > <c>.merged.tsv
LC_ALL=C sort -u <scratch>/oracle/<c>.{linux,win32,darwin}.forms.tsv  > <c>.merged.forms.tsv
.venv/bin/python tools/limit.py --seconds 1800 -- ../opengrep/bin/opengrep scan --json --taint-interfile \
    --taint-interfile-depth=-1 --dataflow-traces --output-enclosing-context --config <rules.yaml> corpus/<c>/<rel> ...
```
`<scratch>` is `<scratch>/scratchpad/feas`, or `--scratch DIR`. The engine is 1.30.0, or `$OPENGREP_BIN`. Every scan's `paths.scanned` listed every file passed (163 and 108), and no scan reported an engine error. Both are self-checks in the script.

The T7 oracle run is the same oracle command with `--root docs/plans/python-map/evidence/feasibility-probes/t7 --platform linux`.

Self-checks, all passing:
- The ceiling arithmetic passes a hand-computed 6-row example (red under a mutation that counts unguarded rows as guarded: `expected (2, 3, 6), got (2, 4, 6)`). The expected `(2, 3, 6)` and `(1, 2, 6)` are worked out by hand in the docstring.
- The `guarded` column is recomputed from the surface (owner module plus every public subclass's module, from `bases=`) and each file's imports (Python `ast`, by prefix). It differs from the oracle's column on **0** of 2,921 pip and 2,647 borg member rows.
- Every member id row has a receiver-form row (0 without one), and no form row sits on a non-member id.

## Step 1: T7, shape reach on the engine

Fixture files: `feasibility-probes/t7/` (`t7.py`, `helper.py`, `decoy_open.py`, `decoy_open_import.py`, `b5_noio.py`). Rules: `feasibility-probes/t7-rules.yaml`. Line numbers are those of the revised fixture (revision 1 added `import typing` at line 16 and lines B8–B11). The Form column is the oracle's own `--receiver-forms` output for that line, not a guess; `(non-member)` means a module-level item. Expected values: `probe` lines are recorded and not asserted, and `(variant)` marks a rule that is not an approved shape.

| Label | Fixture line | Code | Receiver form (oracle) | Shape | Rule | Expected | Engine |
|---|---|---|---|---|---|---|---|
| L1 | t7.py:28 | `subprocess.run(x)` | (non-member) | qualified | `q-subprocess-run` | MATCH | **MATCH** |
| L2 | t7.py:30 | `sp.run(x)` | (non-member) | qualified | `q-subprocess-run` | MATCH | **MATCH** |
| L3 | t7.py:32 | `run(x)` | (non-member) | qualified | `q-subprocess-run` | MATCH | **MATCH** |
| L4 | t7.py:34 | `r2(x)` | (non-member) | qualified | `q-subprocess-run` | MATCH | **MATCH** |
| L5 | t7.py:36 | `os.path.join(a)` | (non-member) | qualified | `q-posixpath-join` | MATCH | **MATCH** |
| L6 | t7.py:38 | `path.join(a)` | (non-member) | qualified | `q-posixpath-join` | MATCH | **MATCH** |
| L7 | t7.py:40 | `join(a)` | (non-member) | qualified | `q-posixpath-join` | MATCH | **MATCH** |
| L8 | t7.py:43 | `c.execute(q)` | local-ctor | ctor | `ctor-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L9 | t7.py:46 | `c.execute(q)` | local-ctor | ctor | `ctor-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L10 | t7.py:48 | `c.execute(q)` | parameter-annotated | typed | `typed-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L11 | t7.py:50 | `return open(p).read()` | construct | ctor | `ctor-io-TextIOBase-read` | MATCH | **MATCH** |
| L12 | t7.py:53 | `return fh.read()` | local-ctor | ctor | `ctor-io-TextIOBase-read` | MATCH | **MATCH** |
| L13 | t7.py:58 | `self.conn.execute(q)` | attribute | import | `import-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L14 | t7.py:60 | `sqlite3.connect(":memory:").execute(q)` | construct | ctor | `ctor-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L15 | t7.py:62 | `c.execute(q)` | any (an unannotated def parameter) | import | `import-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L16 | t7.py:65 | `x.execute("s")` | local-annotated | typed | `typed-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L17 | t7.py:68 | `c.execute("s")` | local-ctor | ctor | `ctor-sqlite3-Connection-execute` | MATCH | **MATCH** |
| L18 | t7.py:71 | `fh.read()` | local-ctor | ctor | `ctor-io-TextIOBase-read` | MATCH | **MATCH** |
| X1-open-read | t7.py:76 | `open(p).read()` | construct | ctor | `ctor-io-TextIOBase-read` | MATCH | **MATCH** |
| X2-open-rb-read | t7.py:78 | `open(p, "rb").read()` | construct | ctor | `ctor-io-BufferedIOBase-read` | MATCH | **MATCH** |
| X3-eval | t7.py:80 | `eval(s)` | (non-member) | qualified | `q-builtins-eval` | MATCH | **MATCH** |
| X3b-open-noshadow-variant | t7.py:82 | `open(p)` | (non-member) | qualified (variant) | `q-builtins-open-noshadow` | MATCH | **MATCH** |
| X4-os-path-join | t7.py:84 | `os.path.join(a)` | (non-member) | qualified | `q-posixpath-join` | MATCH | **MATCH** |
| X5-asyncio-alias | t7.py:86 | `await asyncio.create_subprocess_exec(p)` | (non-member) | qualified | `q-asyncio-subprocess-create_subprocess_exec` | MATCH | **MATCH** |
| X5b-alias-needed | t7.py:88 | `await asyncio.create_subprocess_exec(p)` | (non-member) | qualified, id spelling only (variant) | `q-cse-id-only` | probe | **NO-MATCH** |
| X6-method-ctor | t7.py:90 | `conn.cursor().execute(q)` | construct (`execute`); `cursor` is parameter-annotated | ctor, method constructor + `import sqlite3` guard | `ctor-sqlite3-Cursor-execute` | MATCH | **MATCH** |
| X6b-method-ctor-local | t7.py:93 | `cur.execute(q)` | local-ctor | ctor, method constructor | `ctor-sqlite3-Cursor-execute` | MATCH | **MATCH** |
| D1-decoy-open | decoy_open.py:8 | `open(p)` under a module-level `def open` | (non-member; the oracle emits no site) | qualified | `q-builtins-open` | NO-MATCH | **MATCH (FAIL)** |
| D2-decoy-open-read | decoy_open.py:10 | `open(p).read()` under the same `def open` | any | ctor | `ctor-io-TextIOBase-read` | NO-MATCH | **MATCH (FAIL)** |
| D3-decoy-open-noshadow-variant | decoy_open.py:12 | `open(p)` | (non-member) | qualified (variant) | `q-builtins-open-noshadow` | NO-MATCH | **NO-MATCH** |
| D4-decoy-from-import-open | decoy_open_import.py:6 | `open(p)` after `from mymod import open` | (non-member) | qualified | `q-builtins-open` | probe | **MATCH** |
| D5-decoy-from-import-noshadow-variant | decoy_open_import.py:8 | `open(p)` | (non-member) | qualified (variant) | `q-builtins-open-noshadow` | NO-MATCH | **NO-MATCH** |
| RF-module | t7.py:98 | `os.environ.get("A")` | module | qualified | `q-os-environ-get` | MATCH | **MATCH** |
| RF-module-classmethod | t7.py:100 | `pathlib.Path.home()` | module | qualified | `q-pathlib-Path-home` | MATCH | **MATCH** |
| RF-construct | t7.py:102 | `subprocess.Popen(a).wait()` | construct | ctor | `ctor-subprocess-Popen-wait` | MATCH | **MATCH** |
| RF-local-ctor | t7.py:105 | `pr.wait()` | local-ctor | ctor | `ctor-subprocess-Popen-wait` | MATCH | **MATCH** |
| RF-local-annotated | t7.py:108 | `y.execute(q)` | local-annotated | typed | `typed-sqlite3-Connection-execute` | MATCH | **MATCH** |
| RF-parameter-annotated | t7.py:110 | `c.execute(q)` | parameter-annotated | typed | `typed-sqlite3-Connection-execute` | MATCH | **MATCH** |
| RF-return | t7.py:112 | `get_conn().execute(q)` | return | import | `import-sqlite3-Connection-execute` | MATCH | **MATCH** |
| RF-local-other | t7.py:115 | `z.execute(q)` | local-other | import | `import-sqlite3-Connection-execute` | MATCH | **MATCH** |
| RF-attribute | t7.py:120 | `self.c.execute(q)` | attribute | import | `import-sqlite3-Connection-execute` | MATCH | **MATCH** |
| RF-self | t7.py:123 | `self.rfile.read(1)` | self (`rfile`); attribute (`read`) | import (`socketserver`, `http.server`) | `import-socketserver-StreamRequestHandler-rfile` | MATCH | **MATCH** |
| RF-parameter | t7.py:126 | `list(map(lambda k: k.execute(q), [c]))` | parameter | import | `import-sqlite3-Connection-execute` | MATCH | **MATCH** |
| RF-return-by-ctor | t7.py:130 | `get_conn().execute(q)` | return | ctor | `ctor-sqlite3-Connection-execute` | NO-MATCH | **NO-MATCH** |
| RF-local-other-by-typed | t7.py:133 | `z.execute(q)` | local-other | typed | `typed-sqlite3-Connection-execute` | NO-MATCH | **NO-MATCH** |
| RF-parameter-by-typed | t7.py:135 | `list(map(lambda k: k.execute(q), [c]))` | parameter | typed | `typed-sqlite3-Connection-execute` | NO-MATCH | **NO-MATCH** |
| B1-typed-builtins.str | t7.py:139 | `s.split(",")`, `s: str` | parameter-annotated | typed, FQN `builtins.str` | `typed-builtins-str-split` | probe | **NO-MATCH** |
| B2-typed-short-str | t7.py:141 | `s.split(",")`, `s: str` | parameter-annotated | typed, short `str` (variant) | `typed-short-str-split` | probe | **MATCH** |
| B3-typed-generic-list | t7.py:144 | `xs.append("a")`, `xs: list[str]` | local-annotated | typed, `builtins.list` | `typed-builtins-list-append` | probe | **NO-MATCH** |
| B3b-typed-short-generic-list | t7.py:147 | `xs.append("a")`, `xs: list[str]` | local-annotated | typed, `list` (variant) | `typed-short-list-append` | probe | **NO-MATCH** |
| B4-ctor-builtins-list | t7.py:150 | `xs = list(t); xs.append("a")` | local-ctor | ctor | `ctor-builtins-list-append` | probe | **MATCH** |
| B5-builtin-method-ctor | b5_noio.py:7 | `data = fh.read(); data.split(",")`, no `import io` | local-ctor | ctor, method constructor `$R.read` + C44 guard `import io` | `ctor-builtins-str-split-via-read` | NO-MATCH | **NO-MATCH** |
| B6-typed-union-string-annotation | t7.py:153 | `c: "sqlite3.Connection \| None"` | parameter-annotated | typed | `typed-sqlite3-Connection-execute` | probe | **NO-MATCH** |
| B7-typed-union-annotation | t7.py:156 | `c: sqlite3.Connection \| None` | parameter-annotated | typed | `typed-sqlite3-Connection-execute` | probe | **NO-MATCH** |
| B8-typed-string-annotation | t7.py:158 | `c.execute(q)`, `c: "sqlite3.Connection"` | parameter-annotated | typed | `typed-sqlite3-Connection-execute` | probe | **NO-MATCH** |
| B9-typed-optional-annotation | t7.py:161 | `c.execute(q)`, `c: typing.Optional[sqlite3.Connection]` | parameter-annotated | typed | `typed-sqlite3-Connection-execute` | probe | **NO-MATCH** |
| B10-literal-receiver | t7.py:163 | `",".join([s])` | local-other | literal receiver (variant, option B) | `literal-builtins-str-join` | probe | **MATCH** |
| B11-bytes-literal-receiver | t7.py:164 | `b"".join([b""])` (a `bytes.join` site) | local-other | literal receiver (variant) | `literal-builtins-str-join` | probe | **MATCH** |

Summary:
- **Every required line matches** under its approved shape: the probe-3 forms L1–L18, the slice-5 additions, and one line per receiver form. The module-level lines all match. Every receiver form's lines match its shape, so no form drops out of either ceiling.
- The `ctor` and `typed` shapes do not reach the import-only forms (the three `-by-` lines).
- The C43 alias branch is necessary: `asyncio.create_subprocess_exec(p)` is missed by the id spelling alone (X5b).

**The decoy fails.** The approved C43 bare-builtin branch `open(...)` fires on a call to a module-level `def open` (D1), on its `.read()` chain (D2), and on `from mymod import open` (D4). The engine compares the name, as ENGINE-NOTES §9 already records for a Go local variable shadowing a package.

The cause was checked with a minimal reproducer in `<scratch>/decoy/` (three files, four rules):
- H1 (name-only matching) holds: `open(...)` matched `decoy.py:6`, `decoy.py:8` and `decoy_import.py:5`.
- H2, that `builtins.open(...)` alone reaches `open(p)`, is ruled out: it matched nothing, not even `real.py`.

The variant `q-builtins-open-noshadow` adds two `pattern-not-inside` clauses, `def open(...): ... / ...` and `from $M import open / ...`. It excludes both decoys and keeps the real call (D3, D5, X3b). It does not cover a `def open` that comes after its use, `open = …`, or `import x as open`. This is a precision defect in the approved `matching` shape, not a recall one, so it does not enter the verdict. Slice 7 inherits it.

**Probe findings that make the ctor+typed ceiling an upper bound:**
- `typed` with the public FQN does not match builtins annotations: `s: str` needs `type: str` (B1 vs B2).
- `typed` matches no generic annotation (`list[str]`) under either name (B3, B3b), no union (B6, B7), no string annotation (B8) and no `Optional[...]` (B9).
- A string-literal receiver shape (option B) matches `",".join(...)`, and it also matches `b"".join(...)` (B10, B11): the engine does not tell a `str` receiver from a `bytes` one.
- A builtins value bound from a method constructor carries C44's module guard (`import io` for `fh.read()`). Real files that call `open()` rarely import `io`, so such rows are missed (B5).
- The oracle's forms cannot tell these annotation spellings apart, so the ceiling counts every annotated or ctor-bound row as reached.

## Step 2: receiver-form shares (merged oracle, 3 platforms)

All oracle id rows (lines not starting with `#`) of the merged stdout TSV: pip 5,831 and borg 6,466. This is the straight denominator; the verdict's denominator is the recall-form subset (5,309 and 5,746, see the headline). Of the 5,831 and 6,466:
- member rows (they have a forms row at the same id, file and line): pip 2,917 and borg 2,644;
- module-level rows: pip 2,914 (50.0%) and borg 3,822 (59.1%).

A member row with more than one receiver form counts as reached if any form is (pip 4 rows, borg 3). The `#count` lines are reported beside the denominator and are not in it:

| #count | pip | borg |
|---|---:|---:|
| any | 740 | 2,743 |
| dunder | 64 | 37 |
| private-name | 12 | 2 |
| removed-module | 17 | 0 |
| shadowed / unchecked / not-in-surface / ambiguous | 0 | 0 |

Receiver-form rows per corpus, `guarded/unguarded`. The share is of all member form rows, which excludes `any` (pip 757 rows, id `-`; borg 2,743). The builtins column counts the rows whose owner is a `builtins` class.

| form | reached by | pip g/u | pip share | pip builtins g/u | borg g/u | borg share | borg builtins g/u |
|---|---|---:|---:|---:|---:|---:|---:|
| module | qualified | 60/29 | 3.0% | 0/21 | 114/33 | 5.6% | 0/21 |
| construct | ctor | 42/70 | 3.8% | 0/65 | 59/54 | 4.3% | 4/43 |
| local-ctor | ctor | 389/106 | 16.9% | 8/84 | 244/103 | 13.1% | 12/64 |
| local-annotated | typed | 21/101 | 4.2% | 12/101 | 5/9 | 0.5% | 4/9 |
| parameter-annotated | typed | 119/96 | 7.4% | 34/90 | 17/21 | 1.4% | 0/21 |
| return | import only | 3/8 | 0.4% | 1/8 | 0/0 | 0.0% | 0/0 |
| local-other | import only | 167/1,264 | 49.0% | 90/1,243 | 134/1,458 | 60.1% | 96/1,453 |
| attribute | import only | 220/59 | 9.6% | 41/58 | 179/56 | 8.9% | 21/30 |
| self | import only | 89/75 | 5.6% | 7/4 | 105/13 | 4.5% | 2/3 |
| parameter | import only | 3/0 | 0.1% | 0/0 | 21/22 | 1.6% | 10/22 |
| **total** | | 2,921 | | | 2,647 | | |

C53(2)'s entry set is every `method`/`attribute`/`property` item, so every member row counts. The oracle has no row for a member that is not an item.

`builtins` members *can* be guarded, through a public subclass's module (for example `builtins.dict.get`'s guard modules are `builtins`, `collections`, `enum`, `http.cookies` and `logging.config`). There are pip 193 and borg 149 such rows. This refines slice 4's note "`builtins` members can never be guarded"; the 0-mismatch cross-check confirms the oracle already does this.

pip's `#count any` is 740 while its forms `any` rows are 757. The 17 extra forms rows sit on lines whose `#count` category is `removed-module`: 16 lines, plus 1 line that is both `dunder` and `removed-module`. oracle.py relabels an Any site in a file that imports a removed module as `removed-module` on stdout (`any_category`), but writes the forms row as `any`. 740 + 17 = 757. borg's 2,743 forms `any` rows match 2,742 `any` lines plus 1 line counted both `any` and `dunder`.

## Step 3: the ctor+typed ceiling

Numerator:
- every module-level row, because L1–L7, X3, X4 and X5 all match;
- plus every member row with a form in {module, construct, local-ctor, local-annotated, parameter-annotated}, because all their T7 lines match.

Denominator: the oracle id rows, filtered through recall's `forms_for` for the verdict figure (see the headline table).

| | pip | borg |
|---|---:|---:|
| ctor+typed, recall forms (verdict basis) | 3,431 / 5,309 = **64.6%** | 3,771 / 5,746 = **65.6%** |
| ctor+typed, straight | 3,945 / 5,831 = 67.7% | 4,481 / 6,466 = 69.3% |

**Typed misses.** The oracle's forms cannot see how a receiver is annotated, so `feasibility.py` reads the annotation with Python's `ast`. It takes the receiver name at the site's line, then the annotation that name carries in the innermost enclosing `def`, `lambda` or module scope. An annotation is `plain` (a name or dotted name), `generic`, `union`, `string` or `other`. The approved FQN `typed` shape matches only `plain` non-builtins annotations on the engine (T7 L10, L16 vs B1, B3, B6–B9).

| annotated member rows | pip | borg |
|---|---:|---:|
| builtins owner, plain (`s: str`; the FQN shape misses it, B1) | 90 | 18 |
| builtins owner, generic (`list[str]`) | 135 | 12 |
| builtins owner, union | 12 | 4 |
| other owner, plain (reached) | 77 | 17 |
| other owner, generic | 20 | 0 |
| other owner, union | 3 | 0 |
| other owner, no annotation found | 0 | 1 |
| **typed misses** (all but "other, plain"; "no annotation found" is not counted as a miss) | 260 (non-builtins 23) | 35 (non-builtins 1) |

The 23 non-builtins pip misses (the red-team counted 22):
- `src/pip/_internal/utils/temp_dir.py:144` `ExitStack | None`
- `req/constructors.py:91` and `:92` `re.Match[str] | None`
- `cli/spinners.py:228`, `:231` and `:235` `IO[str]`
- `resolution/resolvelib/factory.py:440`, `:444` and `:469` `Mapping[str, …]`
- `req/constructors.py:574` and `utils/hashes.py:109` `Mapping[str, str]`
- `network/session.py:137`, `:140` and `configuration.py:151` `dict[str, Any]`
- `locations/_distutils.py:92` `dict[str, str]`
- `cli/cmdoptions.py:1015` and `:1023`, `models/format_control.py:46`, `:47` and `:55`, and `models/release_control.py:38`, `:39` and `:49` `set[str]`

borg's one miss is `src/borg/chunkers/failing.py:45` `BinaryIO | None`. Counting all typed misses gives recall forms with phantoms removed: pip 77.0%, borg 85.1% (+import).

## Step 4: import precision on real code (C48)

Rules: one name-plus-guard rule per distinct (member name, shape) among the guarded import-only rows of both corpora. There are 156 rules over 155 names (`values` is both a call and an attribute). They were generated into `feasibility-probes/import-names-1.yaml` and `import-names-2.yaml` and run over both corpora's `.files`.
- Shape: `$X.<name>(...)` when the id is a method, `$X.<name>` otherwise.
- Guard: a `pattern-either` of `pattern-inside: import G ...` over the union of the guard modules of every id with that name in the rows.

Scoring:
- A point is correct when the merged oracle TSV has a row in the point's line span, which is recall.py's `start <= line <= end` rule.
- That row's id must be a member item whose last component is `<name>` and whose guard set meets the rule's guard modules.
- A name clears C48 when, on every corpus where it has ≥ 10 points, precision ≥ 90%. Every shape of the name must clear.

Result: **116 of 155 names clear**, but 105 of those clear only because they have fewer than 10 points on both corpora. Only 11 names with ≥ 10 points pass. All names with ≥ 10 points on some corpus:

| name/shape | pip correct/points | borg correct/points | C48 |
|---|---|---|---|
| add_option/call | 130/130 = 100.0% | 0/0 | PASS |
| args/attr | 7/13 = 53.8% | 4/11 = 36.4% | FAIL |
| astimezone/call | 1/1 | 12/18 = 66.7% | FAIL |
| clear/call | 2/2 | 4/15 = 26.7% | FAIL |
| close/call | 6/10 = 60.0% | 9/28 = 32.1% | FAIL |
| copy/call | 7/11 = 63.6% | 0/1 | FAIL |
| critical/call | 18/18 = 100.0% | 0/1 | PASS |
| debug/call | 77/77 = 100.0% | 2/13 = 15.4% | FAIL |
| dest/attr | 18/18 = 100.0% | 0/0 | PASS |
| errno/attr | 5/5 | 7/10 = 70.0% | FAIL |
| error/call | 14/20 = 70.0% | 3/4 | FAIL |
| exists/call | 2/18 = 11.1% | 8/15 = 53.3% | FAIL |
| exit/call | 2/10 = 20.0% | 0/0 | FAIL |
| flush/call | 5/5 | 5/18 = 27.8% | FAIL |
| format/call | 36/37 = 97.3% | 9/11 = 81.8% | FAIL |
| get/call | 71/91 = 78.0% | 134/284 = 47.2% | FAIL |
| group/call | 17/17 = 100.0% | 21/22 = 95.5% | PASS |
| info/call | 54/55 = 98.2% | 16/26 = 61.5% | FAIL |
| isoformat/call | 1/1 | 7/14 = 50.0% | FAIL |
| items/call | 35/43 = 81.4% | 13/29 = 44.8% | FAIL |
| join/call | 6/6 | 11/11 = 100.0% | PASS |
| keys/call | 9/10 = 90.0% | 5/12 = 41.7% | FAIL |
| match/call | 10/17 = 58.8% | 9/14 = 64.3% | FAIL |
| metadata/attr | 1/16 = 6.2% | 0/0 | FAIL |
| mode/attr | 4/4 | 2/10 = 20.0% | FAIL |
| name/attr | 23/243 = 9.5% | 19/115 = 16.5% | FAIL |
| netloc/attr | 12/16 = 75.0% | 0/0 | FAIL |
| open/call | 3/5 | 10/28 = 35.7% | FAIL |
| pack/call | 0/0 | 9/13 = 69.2% | FAIL |
| parent/attr | 16/18 = 88.9% | 4/4 | FAIL |
| parser/attr | 6/57 = 10.5% | 0/0 | FAIL |
| path/attr | 7/385 = 1.8% | 3/288 = 1.0% | FAIL |
| pop/call | 6/8 | 22/35 = 62.9% | FAIL |
| read/call | 9/12 = 75.0% | 12/44 = 27.3% | FAIL |
| read_text/call | 5/11 = 45.5% | 0/0 | FAIL |
| resolve/call | 8/10 = 80.0% | 0/0 | FAIL |
| scheme/attr | 13/16 = 81.2% | 0/0 | FAIL |
| search/call | 10/11 = 90.9% | 3/5 | PASS |
| send_error/call | 0/0 | 12/12 = 100.0% | PASS |
| send_header/call | 0/0 | 28/28 = 100.0% | PASS |
| send_response/call | 0/0 | 10/10 = 100.0% | PASS |
| set/call | 2/2 | 17/17 = 100.0% | PASS |
| setdefault/call | 11/12 = 91.7% | 17/17 = 100.0% | PASS |
| size/attr | 0/0 | 24/36 = 66.7% | FAIL |
| unlink/call | 0/3 | 8/14 = 57.1% | FAIL |
| unpack/call | 0/0 | 7/10 = 70.0% | FAIL |
| update/call | 13/20 = 65.0% | 9/33 = 27.3% | FAIL |
| values/attr | 19/30 = 63.3% | 0/0 | FAIL |
| values/call | 28/28 = 100.0% | 15/17 = 88.2% | FAIL (borg < 90%) |
| warning/call | 86/87 = 98.9% | 6/13 = 46.2% | FAIL |
| write/call | 18/18 = 100.0% | 29/55 = 52.7% | FAIL |

The pattern: a name clears on the corpus where the stdlib class dominates the name, and fails where a corpus class reuses it. `debug/info/warning` is 100% on pip (stdlib `logging.Logger`) and 15–62% on borg. Reading borg's `debug` points:
- `src/borg/archiver/create_cmd.py:150` `logger.debug("Processing files ...")` is borg's own `LazyLogger`: `logger = create_logger()` at `:44`, and the oracle has no stdlib row at `:150`.
- `src/borg/legacy/remote.py:294` `logging.debug(...)` is the module function `logging.debug`, which is a correct site for that function's entry but an over-match for the member `logging.Logger.debug`.
- `src/borg/logger.py:323` `self.__logger.debug(...)` is `#count any`.
- Correct points: `logger.py:208` and `:265`. That is exactly C48's concern: the import guard proves the module is imported, not that the receiver is its class.

### Points read by hand (CLAUDE.md: read every hit before quoting)

High precision, `add_option/call` on pip (130/130). Each line was read in the source, and `cmdoptions.py:64` was checked against the oracle row `optparse.OptionContainer.add_option call src/pip/_internal/cli/cmdoptions.py 64`:
- `src/pip/_internal/cli/cmdoptions.py:64` `option_group.add_option(option())`, where `option_group = OptionGroup(parser, group["name"])` is two lines above;
- `cmdoptions.py:915` `cmd_opts.add_option(platforms())`, `cmd_opts: OptionGroup`; the same at `:916`, `:917` and `:918` (`python_version()`, `implementation()`, `abis()`);
- `src/pip/_internal/cli/req_command.py:146` `self.cmd_opts.add_option(cmdoptions.dependency_groups())`, and `:147` (`no_clean()`);
- `src/pip/_internal/commands/cache.py:41` `self.cmd_opts.add_option("--format", …)`;
- `src/pip/_internal/commands/completion.py:87`, `:95`, `:103` and `:111`, `self.cmd_opts.add_option("--bash"| "--zsh"| "--fish"| "--powershell", …)`.

All are real `optparse` calls.

High precision, `send_header/call` on borg (28/28). `src/borg/webdav.py` has `from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer` (line 22), and every point is inside its handler subclass (`self` form):
- `webdav.py:417` `self.send_header("Allow", ALLOWED_METHODS)`, `:418` `self.send_header("DAV", "1")`, `:419` `self.send_header("MS-Author-Via", "DAV")` and `:420` `self.send_header("Content-Length", "0")`;
- `:429`, `:430`, `:555` (`Content-Type`), `:556`, `:602` (`Location`), `:603`, `:608` and `:609`.

All are real `http.server.BaseHTTPRequestHandler.send_header` calls.

Low precision, `path/attr` on pip (7/385). The guard is `os`, `urllib.parse` or `http.server`, and wrong points:
- `src/pip/__main__.py:8` `if sys.path[0] in ("", os.getcwd()):` is `sys.path`, a module variable, not a member;
- `__main__.py:9` `sys.path.pop(0)`, `:18` `path = os.path.dirname(os.path.dirname(__file__))` (the `os.path` module) and `:19` `sys.path.insert(0, path)`;
- `src/pip/_internal/build_env/venv.py:41` `TempDirectory(...).path` is a corpus class attribute;
- `venv.py:64` `os.path.join(self._env_path, …)`, `:67`, `:79`, `:94` and `:99` `os.path.exists(...)`;
- `build_env/virtual.py:26` `os.path.normcase(path)` and `:43` `temp_dir.path`.

`$X.path` matches every `os.path.…` spelling, because `os.path` is itself an attribute expression.

Low precision, `get/call` on borg (134/284). Wrong points:
- `src/borg/archive.py:531` `uid = None if numeric else user2uid(item.get("user"))` and `:532` `item.get("uid")`. `item` is an unannotated parameter of `get_item_uid_gid`; the oracle has `#count any` at both lines.
- `:538` and `:539` (`item.get("group")` and `item.get("gid")`);
- `:661` `self.manifest.archives.get(name)` and `:667` `cdata = self.repository.get(id)`, which are corpus classes (`#count any` at 667);
- `:679`, `:680`, `:705`, `:712`, `:752` and `:755`, `self.metadata.get("comment", "")` and similar, where `metadata` is borg's own `ArchiveItem`.

Correct points include `:279` `E_MAP.get(exc_val.errno, BackupOSError)` (a `dict`), `:825` `metadata.get("cwd")`, `:2542` `missing_chunks.get(chunk_id)` and `archiver/_common.py:551` `os.environ.get("BORG_LOCK_WAIT", 10)`. Many "wrong" `get` points are Any receivers, unknown rather than wrong; the robustness row in Step 5 scores them as correct, and the verdict does not move.

## Step 5: the +import ceiling and the verdict

+import numerator = the ctor+typed numerator, plus the guarded import-only rows whose name clears C48 (116 names).

| | pip | borg |
|---|---:|---:|
| +import, recall forms (verdict basis) | 3,703 / 5,309 = **69.7%** | 3,979 / 5,746 = **69.2%** |
| +import, straight | 4,217 / 5,831 = 72.3% | 4,698 / 6,466 = 72.7% |

`Verdict: STOP`: 69.7% < 90% on pip and 69.2% < 90% on borg. The rule is C53(3) as written, computed by `feasibility.py` on C53(2)'s worst-case entry set. The same rule on the straight and phantom-removed figures also gives STOP (`feasibility.py` prints `{'straight': 'STOP', 'straight/nophantom': 'STOP', 'recall/nophantom': 'STOP'}`).

Robustness (+import; information only; no variant reaches 90% on both corpora):

| variant | recall forms pip | recall forms borg | straight pip | straight borg |
|---|---:|---:|---:|---:|
| every probed name cleared C48 | 73.6% | 73.1% | 75.9% | 76.0% |
| C48 rescored with a point on a `#count any` line counted correct (129 names clear) | 71.6% | 71.5% | 74.0% | 74.6% |
| phantom rows removed | 82.8% | 85.8% | 84.5% | 87.7% |
| phantom rows removed, every probed name cleared | 86.7% | 90.1% | 88.0% | 91.4% |
| phantom rows removed, typed misses counted (Step 3) | 77.0% | 85.1% | 79.3% | 87.1% |

## The oracle defect: f-string phantom sites

**Committed `tools/oracle/python/oracle.py` has a ground-truth defect.**
- mypy desugars `f"x{a}"` into `"".join([...])` and `"{}".format(a)`, and the oracle reports both as stdlib sites.
- Reproducer: `<scratch>/fstr/app.py` holds `def f(a: int) -> str: return f"x{a}"`. `limit.py … oracle.py --root <scratch>/fstr --files <scratch>/fstr/files --platform linux --receiver-forms …` prints `builtins.str.format call app.py 2` and `builtins.str.join call app.py 2`, with forms `local-other unguarded`.
- **It must be fixed whatever the user decides about Python**, because every recall figure divides by these rows. The fix needs a regression fixture: a two-line f-string emits no `builtins.str.join` and no `builtins.str.format`.
- The fix is its own change, owned by whoever owns `oracle.py`. It is not part of this evidence slice, which changes no product file.

What this report does in the meantime:
- **Removed:** member rows whose member name is no `ast.Attribute` at that line. That is pip 875 (461 `str.format`, 414 `str.join`) and borg 1,135 (601 and 534). Every one of them is inside an f-string.
- **Not removable** by this filter: rows where an f-string shares a line with a real `.join` or `.format` attribute. The phantom row then has the same (id, form, file, line) as a possible real row, so the two cannot be told apart. There are 6 in pip and 20 in borg:
  - pip: `commands/install.py:742`, `exceptions/build.py:58`, `req/req_dependency_group.py:37` and `:66`, `req/req_uninstall.py:568`, `resolution/resolvelib/base.py:81`, all `str.join`;
  - borg: `helpers/parseformat.py:1086` (`str.format`), then `str.join` at `archive.py:107`, `archiver/_common.py:140` and `:208`, `archiver/analyze_cmd.py:223`, `archiver/mount_cmds.py:26`, `archiver/tag_cmd.py:40`, `archiver/tar_cmds.py:291`, `helpers/argparsing.py:170`, `helpers/fs.py:692`, `helpers/misc.py:58`, `helpers/parseformat.py:173`, `:626` and `:1125`, `helpers/sorting.py:45`, `manifest.py:87`, `repoobj.py:45`, `:48` and `:49`, and `repository.py:2210`.
- **Counted as reached by the straight verdict figure:** phantom `builtins.str.join` rows, pip 30 and borg 21. `join` cleared C48, and those rows sit in files that import a `str.join` guard module. So the uncorrected figures are inflated in the numerator as well as the denominator.

## Sensitivity (not the verdict)

**Every figure in this section is an UPPER BOUND.**
- Module-level reach is assumed from T7 L1–L7 and X3–X5, not measured per id.
- A receiver form counts as reached whether or not the id's constructor is in `returns=` (B5).
- The rows marked "typed misses counted" subtract the annotations the approved `typed` shape misses on the engine (Step 3). The others do not.

They show what later design choices would buy. They do not change the verdict.

**(a) The `builtins` module removed, except the items a security map plausibly labels.** Every `builtins` member row is removed, along with every `builtins` module-level row except `open`, `eval`, `exec`, `compile`, `__import__`, `input` and `print`. The f-string phantom rows go with the builtins members.

| | pip straight | pip recall forms | borg straight | borg recall forms |
|---|---:|---:|---:|---:|
| rows | 2,725 | 2,562 | 2,560 | 2,403 |
| ctor+typed | 84.0% | 83.2% | 86.4% | 85.9% |
| +import | **92.7%** | **92.4%** | **93.1%** | **92.6%** |
| +import, typed misses counted | 91.8% | 91.5% | 93.0% | 92.6% |
| (the first draft's (a): builtins *members* only removed, +import) | 95.0% | 94.4% | 96.2% | 95.5% |

**Beside it, security members only (heuristic (d) below, member rows only):**

| | pip straight | pip recall forms | borg straight | borg recall forms |
|---|---:|---:|---:|---:|
| rows | 570 | 564 | 477 | 435 |
| ctor+typed | 71.4% | 71.3% | 65.2% | 63.9% |
| +import | 77.4% | **77.3%** | 87.4% | **86.2%** |
| +import, typed misses counted | 77.4% | 77.3% | 87.4% | 86.2% |

Shortfall by owner (recall forms, unreached rows):
- pip: `logging.Logger` 91, `pathlib.Path` 10, `tarfile.TarInfo` 6, `urllib.parse.SplitResult` 6, `pathlib.PurePath` 5, `tempfile._TemporaryFileWrapper` 4;
- borg: `pathlib.Path` 17, `io.BufferedIOBase` 10, `logging.Logger` 8, `pathlib.PurePath` 7, `asyncio.subprocess.Process` 6, `http.server.BaseHTTPRequestHandler` 3.

pip's `logging.Logger` rows are `self.debug/info/warning/error` on pip's own `Logger` subclass, mostly in files that do not import `logging`.

So the builtins-free figure clears 90%, but only because module-level rows carry it. For security-relevant *members*, the ceiling is 77% on pip.

**(b) Unguarded name-only rules for `builtins` member names.**
- There are 46 names from the builtins rows in import-only forms, written as `$X.<name>(...)` or `$X.<name>` with no guard (`feasibility-probes/builtins-names-1.yaml`). A point is correct when the oracle has a `builtins.*` member row of that name in its span.
- 18 names clear 90% wherever they have ≥ 10 points: `bit_length capitalize count difference discard extend find format_map insert intersection isdigit issubset rpartition rsplit splitlines title to_bytes upper`. Of those, only `extend` (pip 42/43) and `splitlines` (pip 19/21) have ≥ 10 points.
- The big names fail: `append` pip 155/161 = 96.3% but borg 158/176 = 89.8%; `join` pip 136/240 and borg 126/173 (`os.path.join` spellings); `get` pip 35/92 and borg 52/321; `split` borg 17/57; `startswith` borg 26/70.
- Counting the clearing names' rows as reached: recall forms pip 70.6%, borg 69.6% (straight 73.1% / 73.0%).
- If every builtins name counted: recall forms 96.3% / 96.9%. This figure is unsound as a design: most of those names fail C48, and it credits the f-string phantom rows, which no rule can match.

**(c) Top 20 unreached member names by site count** (recall forms, phantom rows removed, after +import). `f/g` and `f/u` are form/guarded and form/unguarded rows.

pip:

| name | sites | owners | forms |
|---|---:|---|---|
| join | 122 | builtins.str 122 | local-other/u 122 |
| append | 115 | builtins.list 115 | local-other/u 104, attribute/u 11 |
| format | 46 | builtins.str 45, logging.Formatter 1 | local-other/u 44, local-other/g 1, self/g 1 |
| debug | 39 | logging.Logger 39 | self/g 20, self/u 19 |
| get | 30 | builtins.dict 18, email.message.Message 9, typing.Mapping 3 | attribute/g 13, local-other/u 9, local-other/g 6, self/g 2 |
| info | 28 | logging.Logger 28 | self/u 27, self/g 1 |
| startswith | 27 | builtins.str 27 | local-other/u 20, attribute/u 7 |
| strip | 27 | builtins.str 27 | local-other/u 22, return/u 5 |
| values | 27 | builtins.dict 25, collections.OrderedDict 1, optparse.OptionParser 1 | attribute/g 16, attribute/u 5, local-other/g 4, local-other/u 1 |
| split | 23 | builtins.str 23 | local-other/u 19, attribute/u 3, self/u 2 |
| items | 21 | builtins.dict 19, configparser.RawConfigParser 2 | attribute/g 12, local-other/g 6, local-other/u 1, return/g 1 |
| endswith | 18 | builtins.str 17, builtins.bytes 1 | local-other/u 17, self/u 1 |
| name | 17 | tarfile.TarInfo 5, typing.IO 5, logging.Logger 2, os.DirEntry 2 | local-other/g 11, attribute/g 3, self/g 2, local-other/u 1 |
| extend | 15 | builtins.list 15 | local-other/u 13, attribute/u 2 |
| lower | 13 | builtins.str 13 | local-other/u 10, attribute/u 3 |
| splitlines | 13 | builtins.str 13 | local-other/u 12, return/u 1 |
| warning | 12 | logging.Logger 12 | self/u 8, self/g 4 |
| decode | 11 | builtins.bytes 11 | local-other/u 6, attribute/u 5 |
| write | 11 | typing.IO 9, configparser.RawConfigParser 1, tempfile._TemporaryFileWrapper 1 | attribute/g 6, local-other/g 3, parameter/g 1, local-other/u 1 |
| add | 9 | builtins.set 9 | attribute/u 7, local-other/u 2 |

borg:

| name | sites | owners | forms |
|---|---:|---|---|
| append | 136 | builtins.list 136 | local-other/u 129, attribute/u 7 |
| join | 111 | builtins.str 94, builtins.bytes 17 | local-other/u 111 |
| get | 56 | builtins.dict 40, email.message.Message 6, configparser.ConfigParser 5, typing.Mapping 5 | parameter/u 12, attribute/g 12, attribute/u 11, local-other/g 7 |
| format | 31 | builtins.str 30, logging.Formatter 1 | local-other/u 27, attribute/u 2, local-other/g 1, self/g 1 |
| size | 26 | struct.Struct 26 | attribute/g 18, attribute/u 6, local-other/g 2 |
| items | 24 | builtins.dict 21, collections.OrderedDict 1, configparser.RawConfigParser 1, types.MappingProxyType 1 | local-other/u 7, attribute/g 7, local-other/g 6, attribute/u 2 |
| pop | 22 | builtins.dict 13, builtins.list 6, collections.OrderedDict 3 | attribute/g 7, parameter/g 7, local-other/u 3, attribute/u 2 |
| errno | 20 | builtins.OSError 20 | local-other/u 13, local-other/g 7 |
| values | 13 | builtins.dict 11, collections.OrderedDict 2 | local-other/g 6, attribute/g 4, local-other/u 2, attribute/u 1 |
| write | 13 | io.BufferedIOBase 9, typing.IO 2, configparser.RawConfigParser 1, io.TextIOBase 1 | attribute/g 12, self/g 1 |
| encode | 12 | builtins.str 12 | local-other/u 6, parameter/u 5, attribute/u 1 |
| match | 9 | re.Pattern 9 | attribute/g 8, local-other/g 1 |
| sort | 9 | builtins.list 9 | local-other/u 9 |
| unpack | 9 | struct.Struct 9 | attribute/g 6, attribute/u 2, local-other/g 1 |
| name | 8 | pathlib.PurePath 6, os.DirEntry 2 | local-other/g 6, attribute/g 3 |
| open | 8 | pathlib.Path 8 | local-other/g 4, attribute/g 4 |
| add | 7 | builtins.set 7 | attribute/u 4, local-other/u 3 |
| pack | 7 | struct.Struct 7 | attribute/g 7 |
| startswith | 7 | builtins.str 5, builtins.bytes 2 | local-other/u 6, parameter/u 1 |
| close | 6 | typing.IO 4, io.IOBase 2 | self/g 2, attribute/g 2, attribute/u 2 |

**(d) Security-module heuristic.** This is a coarse, documented heuristic, **not the map**. An id counts when its module (a member's owner's module) equals or is a submodule of one of `subprocess os os.path posixpath ntpath shutil socket ssl http urllib sqlite3 pickle marshal json xml tarfile zipfile tempfile hashlib hmac secrets logging io pathlib asyncio.subprocess`, or when the id is `builtins.open`.
- `posixpath` and `ntpath` are added because `os.path` ids live there.
- Private implementation modules (`_hashlib`) are not included.

| restriction (+import; ctor+typed in brackets) | pip straight | pip recall | borg straight | borg recall |
|---|---:|---:|---:|---:|
| all module-level rows + heuristic member rows | 96.3% (95.3%) | 95.7% (94.6%) | 98.6% (96.1%) | 98.3% (95.6%) |
| heuristic rows only (module-level and member) | 91.0% (88.6%) | 90.8% (88.3%) | 95.1% (86.3%) | 94.7% (86.2%) |
| heuristic member rows only | 77.4% (71.4%) | 77.3% (71.3%) | 87.4% (65.2%) | 86.2% (63.9%) |

## Ways forward

The options with the figures this slice measured, and the red-team's soundness judgement for each (red-team recheck, slice 5). Choosing among them is the user's call at Gate 1.

- **A1:** sound and required.
- **A2:** sound only under points 1–5 as written below.
- **B:** the unguarded-name form is unsound as measured; the literal and short-name form is useful only together with A2.
- **C:** sound only as an explicit user decision with the number fixed before remeasuring. It has the highest goalpost risk (any bar ≤ 69% passes today) and breaks comparability with Go's 93.9–100%.
- **D:** sound and safe, but premature, because the STOP applies to the worst-case set, not the product bar.

**A1: fix the oracle (required under every option).**
- Remove the f-string phantom sites from `oracle.py`, with the regression fixture above.
- It moves the C53(2) figure from 69.7% / 69.2% to 82.8% / 85.8% (recall forms). That is still STOP under C53(2).
- It is required because every later recall figure depends on the oracle, including the product bar's.

**A2: the entry set is the product's own mapped set, chosen before measuring.** Replace C53(2)'s worst case with the set the map will actually contain, under a rule fixed before any figure is computed against it. The Gate 1 bar is defined over mapped items (01-product.md:17). For A2 to be a measurement and not a moved goalpost, it must show five things:
1. **The rule for the entry set is fixed first.** It is written from the classification rules in `schema/roles.yaml` and approved before it is run against pip or borg. It is not a list tuned on these corpora. It cites the Go precedents: `strings.*`, `bytes.*` and `slices.*` excluded (go.yaml:1551, :1234, :1545), and `fmt.Sprintf` mapped as propagator/format (go.yaml:423), so real `str.format` uses probably stay mapped. It applies alike to member items and module-level items.
2. **The fixed oracle is used (A1),** with recall.py's `forms_for`, and each corpus is reported on its own.
3. **Recall is engine-measured per entry.** Before GO this means hand or throwaway rules for the classified ids that pip and borg use (1,092 distinct ids, 446 of them members), classified without looking at their receiver forms and committed before any figure is computed. Generated rules (slice 7) can come only after a Gate 4 change, because C52 starts slice 6 only after GO. The ceilings here are upper bounds (Step 3, T7 B-lines).
4. **Every `via: import` entry meets C48 on real code.**
5. **What the entry set leaves out is reported:** its oracle rows and their share of each corpus, next to the recall figure. Recall over the mapped *member* entries is reported next to the total, so that assumed-reached module-level rows cannot carry the bar. The shape defects found here are fixed: the `open` decoy, and annotation spellings.

The sensitivity figures show why point 5 matters. Removing builtins takes the ceiling from 69.7% to 92.4% on pip. Removing further unreached owners would move it again.

**B: new shapes, with literal receivers and short-name `typed`.**
- Add a string-literal receiver shape (`"...".join(...)`, `"{}".format(...)`) and a short-name `typed` for builtins (`type: str`, which matches: T7 B2).
- With the phantom rows removed, the ceiling becomes pip 86.2%, borg 88.8% (recall forms). Straight it is pip 87.6%, borg 90.3%.
- These figures are **not engine-measured** beyond the T7 probes (B2, B10, B11).
- Counting every non-plain annotation as a miss (short-name `typed` still misses `list[str]`, B3b) gives recall forms pip 82.4% and borg 88.4%.
- The literal shape cannot tell `str` from `bytes` receivers (B11). There are 161 literal-receiver rows in pip and 150 in borg.
- The **unguarded-name variant** (name rules for builtins members with no guard) was measured in sensitivity (b) and is **unsound**: the frequent names fail C48 (`append` borg 89.8%, `join` 136/240, `get` 35/92 and 52/321).

**C: lower the bar.**
- A Gate 1 change to the 90% recall figure.
- Under C53(2), the measured ceilings it would have to accommodate are 69.7% / 69.2% (82.8% / 85.8% after A1). These are upper bounds, so the achieved recall would be lower.

**D: park Python.**
- Stop after slice 4 and keep Go as the only language.
- Slices 1–4 (the pinned oracle, the surface, the corpora, the run limits) stay committed and reusable. A1 is still needed before any future Python recall figure is trusted.

**The goalpost risk (applies to A2, B and C).** Once these figures are known, any entry set, shape set or bar can be chosen to clear 90%.
- A2 guards against it by fixing the entry-set rule before measuring, and by reporting what it excludes.
- B guards against it only by engine-measured precision of each new shape on both corpora (C48 does not cover them), including the `str`/`bytes` confusion (B11: 17 borg `bytes.join` rows would match a `str.join` rule). B does not change the entry set, so by itself it stays STOP under C53(2) (86.2% / 88.8%). It helps only for the builtins items that A2 keeps mapped, such as `str.format`.
- C is the only option that changes the product statement itself.

## Limitations

- **The ceilings are upper bounds.**
  - They count receiver forms, not per-id rule reach. A `local-ctor` or `construct` row counts as reached even when its constructor is not in any `returns=`; a builtins value from a method constructor is missed in real code (B5).
  - Annotated rows count as reached in the headline even when the annotation is builtins, generic, union or string, which the approved `typed` shape misses (Step 3 gives the corrected figure).
  - Module-level rows are assumed reached per spelling (L1–L7, X3–X5); `ref` uses of variables, aliases and attributes were not probed per id.
- **The direction of the per-entry correction.** For `ctor`, `typed` and the qualified pattern, a per-entry measurement from the slice-7 generator can only lower these figures. For `import` it can go either way.
  - A map entry's guard is its own owner-plus-subclasses modules, which is narrower than this slice's union over every id sharing a name. A per-entry rule can therefore be more precise and clear C48 where the name-union rule failed. That would raise the +import figure, up to the "every probed name cleared" row (73.6% / 73.1% recall forms; 86.7% / 90.1% with phantoms removed).
  - A per-entry rule can also lose rows. So the +import figure is not a strict upper bound for a per-entry map, and "every probed name cleared" is the relevant ceiling for `import`.
- C48 precision scores a point on an Any receiver as wrong, as recall.py's over-match does. The robustness row shows the verdict does not depend on this.
- C48 precision is scored against every oracle row at the point's line, not only the recall-form rows. It is a per-name property of the rule, independent of the denominator.
- An `import` point counts as correct only against a *member* id with a matching guard set. A module-level function hit by `$X.join(...)` (`os.path.join`) counts as wrong.
- Guard modules are the union over both corpora's ids for a name, which is one rule set for both corpora.
- The f-string filter is `ast`-based. It removes rows with no attribute of the member's name at that line, and leaves 6 / 20 rows it cannot decide (listed above).
- The annotation lookup resolves a receiver name to its annotation in the innermost enclosing scope by name. It does not follow reassignment, `global`, or class-level annotations; 1 borg annotated row found no annotation and is not counted as a miss.
- The T7 oracle run is linux only. The fixture is platform-neutral.
- The script's default scratch path is this session's; pass `--scratch` elsewhere. The oracle cache is keyed by file name only, so run `--fresh` after any corpus or oracle change.

## Differs from the design (C53, T7, T26)

1. **Framing.** The verdict applies to C53(2)'s worst-case entry set, not to the product bar, which is defined over mapped items (01-product.md:17; recall.py L90–110).
2. **Denominator.** The verdict figure uses recall's `forms_for` (03-program-design.md L356–360). The first draft used every oracle id row, which is still reported as "straight".
3. **T7 decoy (C43 bare-builtin branch) fails:** the engine matches `open(...)` against a local `def open` and a `from m import open`. The approved shape needs shadow exclusions. The variant that passes is measured above (D3, D5, X3b) and is carried to slice 7. `feasibility.py` exits 1 for these two lines by design.
4. **T7 runs as an evidence fixture with `# T7 <label> <expect> <rule>` tags,** not as `tests/python/poi-sink.py` under `--test` (C51, C55). It gains probe lines B1–B11 and D3–D5, and a lambda line for `parameter`, because an unannotated `def` parameter is `any` to mypy (L15).
5. **The `typed` shape with a public FQN misses builtins, generic, union, string and `Optional` annotations.** 03-program-design.md `matching` assumes FQN `typed` reaches every annotated receiver.
6. **C44's method-constructor guard misses builtins results** (B5) in files that do not import the method's module.
7. **The oracle emits f-string phantom sites:** a ground-truth defect in committed `oracle.py`. It must be fixed as its own change, with a regression fixture.
8. **`builtins` members can be guarded** via subclass modules (pip 193 and borg 149 rows). This refines the slice-4 carried note.
9. **Precision scoring** uses recall.py's span rule and member-id matching, and a name clears only if all its shapes clear (`values` call and attribute).
