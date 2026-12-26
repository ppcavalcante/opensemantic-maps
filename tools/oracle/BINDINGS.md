# Static declaration binding protocol, version 1

Each existing oracle accepts optional `--bindings PATH`. It writes a JSON sidecar after successful analysis. Omitting the argument preserves the API TSV and other existing outputs. Go accepts the option before its package patterns; the other launchers accept it among their oracle options. `tools/oracle/bindings.json` declares the protocol capability. There is no dependency installation or target-code execution associated with this option.

The sidecar has `schemaVersion: 1`, `language`, and `frames`. Python also reports source-anchor failures in `diagnostics` rather than guessing by line or name. Existing partial/error-file diagnostics remain relevant. A frame records backend, dispatch, receiver, call, arguments, target declaration (or null), and gaps. All source spans are zero-based byte ranges `[start,end)` of the file as stored, relative to the selected source root: UTF-8 byte ranges for a UTF-8 file (for Python's other encodings, see Stated limits). A parameter span denotes the written formal, including type syntax where available. Go grouped formals use each name's span; unnamed formals retain their slot and field span.

The producer associates compiler symbols with source declarations in the analyzed project. It reuses the existing compiler result: Go packages/types, the TypeScript program/checker, the mypy build, javac Trees, or PHPStan reflection. Python joins mypy and source AST nodes only at exact source starts, disambiguating by ends. PHP indexes selected declarations by resolved canonical name and declaring file, requiring a unique declaration, and restores original named arguments before recording them. It does not import target files or Composer configuration.

Consumers must capture source from the same immutable input, check span containment and hashes, scope both the call and target, and preserve explicit unsupported forms. Only exact positional actual/formal counts with static declaration dispatch, no receiver and no gaps qualify for complete associations. Zero actuals are complete only for a genuine zero-formal declaration. Empty variadic calls remain partial. Named, optional, defaulted, destructured, by-reference, variadic and spread forms are recorded without invented positional associations. Only free project functions and Java static project methods are supported as targets in this version. Other dispatch forms are unresolved.

A static declaration association is not runtime callable identity, execution, reachability, dataflow, or an effective security control. Compiler diagnostics can invalidate associations; their presence keeps frames partial. Missing frames never prove absence of calls. AST traversal and source indexing are analysis only.

## Optional method and diagnostic evidence

Protocol 1 also carries compiler-selected project method declarations as `method-declaration-candidate`, with a `runtime-receiver-identity-unproven` gap. This does not resolve runtime overrides, aliases, monkey-patching, decorators or dynamic receiver identity. Go types selections, TypeScript method symbols, mypy instance/TypeInfo members, javac method elements and PHPStan single-class method reflections select source declarations. Abstract/missing/ambiguous declarations remain unresolved. Complete static free-function and Java static-method association rules are unchanged.

An optional `receiverSource` records the written receiver or qualifier as an exact call-contained span, a byte range like every other span. A class qualifier or Go method expression is not an object-value identity; implicit receivers can have no written source. Consumers must check containment and worker scope. Method candidates do not receive complete positional associations, even at zero arity.

An optional root `compilerDiagnostics` list retains available file, provider position/kind and diagnostic message. Positions are diagnostic metadata, not exact expression joins. It is separate from Python/PHP source-indexing `diagnostics`. Global compiler diagnostic gaps remain in frames; the absence of a local diagnostic never clears them. API TSV output and analysis safety rules are unchanged when requesting this optional evidence.

## Stated limits

- A span is a byte range of the file as stored. A Python file in another PEP 263 encoding, or with a UTF-8 BOM, keeps its own bytes, so the bytes a span covers are in that encoding.
- `compilerDiagnostics` text is copied as the compiler wrote it: no oracle bounds its size or escapes format characters in it.
- Go, JavaScript and Python (`oracle.py:531`) write the sidecar in place, with no temporary file and rename, so a failed write can leave a truncated sidecar.
- No oracle removes an older sidecar at `--bindings PATH` when a run fails: a file left there may come from an earlier run.
- Go's `compilerDiagnostics` `position` is the loader's position string, which may hold an absolute path.
- PHP replaces invalid UTF-8 in a name with U+FFFD (`JSON_INVALID_UTF8_SUBSTITUTE`), with no diagnostic (`Bindings.php:118`).
- PHP drops a frame with no diagnostic if its write fails (`Bindings.php:70-72, 118`).
- A Python file whose coding cookie names a UTF-16 or UTF-32 codec can get silently shifted spans. A round-trip check (`text.encode(enc) == raw[bom:]`) would refuse such a file; it is not done.
- In PHP, if the sidecar's rename fails after `--out` was renamed, the new TSV is unlinked, and an older TSV it replaced is gone too (`launch.py:244-248`): the run fails closed, with neither output left.
