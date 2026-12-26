## What problem do we have?

Gate 1 fixed what the PHP map covers. It left five questions to this Gate:
the latest-8.x pin and the surface source (C3), the two corpora (C6), the
oracle (C7), the floor marker (C8), and how stream URLs are matched (C11).
The red team found six MAJOR gaps in the draft. The two biggest: "0
unreviewed" was counted over an undefined set of 202 stub directories, and
Cacti would have about 200 `source-sink` entries to read by hand. The threat
model found a Critical risk: corpus or package code could run inside PHPStan
(TPH1).

## How will we solve it?

Each Gate 1 requirement and the module that fulfils it:

```text
Gate 1 requirement                    -> module (rows)
every name decided, 0 unreviewed      -> build/surface_php.py + module table +
  (C1, C2, C4, C9, C12, C13; C5 (1))     two supplements ->
                                         coverage/php-api-surface.txt
                                         (C21, C22, C43, C48)
labels, closed vocabulary             -> maps/php.yaml; schema/roles.yaml
                                         unchanged
an anchored map in seconds            -> build/lang/php.py -> rules/php/
                                         (C23, C24, C41, C44); tools/feed.py
                                         <file> anchor (C27)
stream URLs are names (C10, C13)      -> stream supplement + path= detail,
                                         read by generator and oracle
                                         (C18, C45, C49)
+overlay recall >= 90%, map alone     -> tools/oracle/php/, build/overlay_php.py,
  beside it (C5 (2), C7)                 tools/recall.py php branch
                                         (C16, C17, C25, C26, C34)
two pinned corpora (C6)               -> corpus.yaml, tools/corpus.py,
                                         tools/phpdeps.py (C19, C28, C35)
floor (C8)                            -> tools/floor.py phpcs mode +
                                         tools/oracle/php/floor-keys.txt (C20)
source-sink read by hand (C5 (3))     -> tools/compose.py; constant-path
                                         include/require skipped (C42)
cross-check reads 0 (C5 (4))          -> PHP cross-check on crosscheck-express.py's
                                         hardened reader (C30)
```

```text
maps/php.yaml                  # the artifact: entries and exclusions
build/surface_php.py           # stubs from the pinned phar -> surface
build/lang/php.py              # PHP pattern shapes and the C46 fallback
build/overlay_php.py           # per-file overlay rules from #fact lines
tools/oracle/php/              # our PHPStan extension, bootstrap.php, the
                               #   neon template and launcher
tools/oracle/php/deps/cacti.lock  # reviewed lock
tools/phpdeps.py               # check-lock, fetch, verify, digest
```

`make regress-php`, per corpus: `corpus.py verify` -> `phpdeps.py` (Cacti)
-> PHPStan oracle -> `scan.sh` -> `feed.py` -> `overlay_php.py` -> scan ->
`recall.py` (map alone, +overlay) -> `floor.py` -> `compose source-sink`.
Every Go, Python, Java, JavaScript and Express output stays byte-identical.

Your decisions:

```text
8.6 is the upper bound; read from an RC until the 2026-11-19 GA   C14
surface = the phpstorm-stubs inside the pinned phpstan.phar        C15, C21, C43
  (f690ff36), checked against PHPStan 2.3.5's lock
oracle = PHPStan 2.3.5 + our extension                             C16
  run by Homebrew php 8.5.12, phar pinned by sha256, no Composer   C17
corpora = FreshRSS and Cacti at their commits; Adminer alternate   C19
floor = phpcs:ignore / phpcs:disable naming a listed key;          C20
  reads 0/0 on both, reported, not deciding
a stream URL counts at a path argument, scheme in any case         C18, C45
SAPI directories (apache, fpm, litespeed, phpdbg) are surface      C48
socket transports (tcp://, ssl://, unix://, ...) are surface       C49
transferred risks accepted, plus a phpstan.phar.asc check          C40
```

Later rows amended three of your answers:
- **C14** (the 8.6 GA re-pin), by C43: at the GA only the php-src
  supplements and the UPGRADING removals move, and the stub names stay at
  C21's commit. The RC->GA UPGRADING diff is recorded as a check.
- **C15** (the stubs), by C21 (the snapshot inside the pinned phar, not the
  v2026.2 tag), C43 (a reviewed table mapping each of the 202 stub
  directories to a module or `out of scope (reason)`) and C48 (the SAPI
  directories).
- **C18** (stream URLs), by C45 (a reviewed `path=` field. Oracle stream
  sites are limited to the engine's measured constant forms, and the rest
  are `#count stream-wider`) and C49 (socket transports, at the address
  argument of `stream_socket_client`, `stream_socket_server` and
  `fsockopen`).

C42 takes constant-path `include`/`require` uses out of the recall count.
These are a literal, or `__DIR__`/`__FILE__`/a defined constant
concatenated with literals. The oracle emits `#literal` lines, as js-map did
for `require` (`globalThis.require`'s `skip_literal: [0]`, js-map C94).
C48 and C49 widen how Gate 1's C1 ("PHP itself") and C13 ("every stream URL
PHP itself provides") are read. You answered both (Q18, Q19), so Gate 1 is
not reopened.

**Engine shapes** (C24, from probe-1):
- Free functions use `$F(...)` with a case-insensitive regex that also takes
  `\f`, with a `use function` guard.
- The eight superglobals are written bare; `$GLOBALS` needs a `$V` regex form.
- Typed receivers use `metavariable-type` (`T` and `\T`), with methods
  through `$X->$M(...)`. Statics, `new T(...)` and the constructs follow.
- No rule contains a `namespace $N` pattern.
- C44 adds a `parent::` form and subclass branches over `bases=`. C41 gives
  the oracle and the map one site rule (echo/print only when an argument is
  not a plain string literal).
- Known misses: first-class callables; nullable, union and docblock-typed
  receivers; and typed or promoted properties until a generic form is
  measured.

**Security posture** (C31–C38, for any repository, C39):
- No corpus code runs. PHPStan starts from a fresh, empty cwd with our
  per-run neon and one bootstrap, ours.
- `env -i`, with `allow_url_fopen=0`.
- An `open_basedir` jail.
- A site counts only when its declaration is a kept stub.
- Safe extraction: no `..`, links or duplicates, with size caps and no
  credentials.
- Corpus text never written into rules.
- Fail-closed counts and escaped output.

**The red team's fixes**: F1–F6 became C41–C46, and the MINOR notes C47.
**The cost check** (C46) comes before any classification: a synthetic
all-mapped map is scanned on Cacti. Over half of `SCAN_SECONDS` (1,800 s, or
`SCAN_SECONDS_cacti` if set), the forms fall back in this order: literal
function names, then literal method names, then one alternation rule per
role. You confirm the fallback taken at that slice's presentation.

## How will we confirm it is solved?

Planned, not run yet:

```text
every surface name             -> 0 unreviewed            -> coverage report
FreshRSS, Cacti uses of mapped -> >= 90% +overlay; map    -> recall.py vs the
  names                           alone reported beside      PHPStan oracle
phpcs marker lines             -> 0/0 on both, reported   -> floor.py
each new source-sink function  -> read by hand            -> compose
bundled php/lang names         -> 0 unclassifiable        -> C30 cross-check
stubs commit != PHPStan lock   -> surface build stops     -> surface_php.py
TPH1 canary corpus             -> no marker appears       -> oracle launcher
synthetic all-mapped scan      -> <= half SCAN_SECONDS,   -> C46 slice
  on Cacti                        else ordered fallback
existing maps                  -> byte-identical          -> make check drift
```

Recommendation: approve Gate 2. Your answers resolve every Gate 1
deferral. The map and the oracle read the same stubs by construction. The
red team's six findings and the threat model's eight threats are each
adopted as a row.

Limits:
- Open probes for Gate 3:
  - the `print` guard (C41);
  - the constant-path skip (C42);
  - a generic typed-property form (C24);
  - `open_basedir` under PHPStan (C33): if PHPStan cannot run under it, the
    plan stops for you;
  - the namespace-guard over-matches (C24): a project function or class
    named like a built-in.
- 8.6 is an RC until 2026-11-19 (C14 as amended by C43).
- +overlay recall is not independent of the oracle, so map alone is shown
  beside it.
- No engine scan or PHPStan run has touched either corpus yet. probe-1 ran
  on hand-written fixtures, and the red-team census was text regexes.

Status: Gate 2 QA READY on round 3, sealed and verified (`gate-qa verify
--gate 2` printed {"verdict":"READY","files":12}). Rounds 1 and 2 were
REVISE, with document fixes only.

Sources: `docs/plans/php-map/02-architecture.md` (C3, C6–C8, C11,
C14–C49, Program behavior, Fit, Flow, Constraints, External);
`gate-2-qa.md`; `01-product.md`; `evidence/` (probe-1.md, red-team-1.md,
threat-model-1.md, research-1.md, research-2.md, corpus-candidates.md,
repository-structure.md).

Approve Gate 2, or what should change?
