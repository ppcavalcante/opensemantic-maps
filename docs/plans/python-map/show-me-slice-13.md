## Delivered

`maps/python.yaml` now classifies the 1,979 unreviewed ids of slice 13's 31 modules (OS, process and files). Three parallel classifiers wrote them, and every id was checked mechanically: exactly once, a valid `schema/roles.yaml` label, no `via`, no globs. No tool or generator code changed. The diff is map data, one fixture annotation and generated output.

| group | modules | ids | entries | exclusions |
|---|---|---:|---:|---:|
| A | os, posixpath, ntpath, genericpath, shutil, pathlib, tempfile, glob, fnmatch, filecmp, fileinput, linecache, io | 721 | 145 | 576 |
| B | builtins, sys, subprocess, pipes, pty, atexit, posix, nt | 526 | 31 | 495 |
| C | errno, signal, fcntl, select, stat, mmap, selectors, resource, pwd, grp | 732 | 12 | 720 |

```diff
 maps/python.yaml
-  247 entries, 850 exclusions
+  435 entries (472 labels), 2,641 exclusions
+  via fix from slice 12: `import` dropped from subprocess.Popen.stdin/stdout/stderr,
+    subprocess.CompletedProcess.stdout/stderr, asyncio.subprocess.Process.stdout/stderr
+    (each keeps [ctor, typed])
 tests/python/poi-source.py      # annotation only: ruleid: io.FileIO.read, io.IOBase.read
 rules/python/  tests/python/generated/  coverage/python-coverage.json   # regenerated
+  472 rules: sink 239, source 121, config 33, propagator 32, sanitizer 28, crypto 12, entrypoint 6, guard 1
```

## Proof

```text
unreviewed ids in slice 13's modules   1,979 -> 0
make check        exit 0; Ran 174 tests / OK (skipped=90); passed=70 failed=0
make oracle-test  exit 0; Ran 146 tests / OK (skipped=4)
make regress      exit 0      recall           precision        scan (SCAN_SECONDS 1800)
                       pip    92.8% -> 92.3%   93.4% -> 91.1%   40.69 s -> 50.25 s
                       borg   94.0% -> 93.7%   88.0% -> 85.3%   56.72 s -> 70.66 s
```

- **`sys.std*` fix landed:** 0 of the 13 mislabels remain. borg source-sink functions fell 39 -> 34, because the 5 dropped functions were invented intersections. Cost: 6 true pip sites (`subprocess.Popen.stdout` 0/4, `.stdin` 0/2), where `Popen(...)` is assigned inside `try:` and `ctor` cannot reach the later use.
- **Precision drop:** new entries add 35 over-match points on pip and 59 on borg. Nearly all come from `io.IOBase.read`/`write`, `io.FileIO.read` and `io.RawIOBase.write` (finding 1).
- **C54:** recall is at least 90% on both corpora. Two `via: import` entries fall below the floor: `io.BufferedIOBase.read` (pip 33.3%, borg 27.1%) and `logging.Logger.info` (borg 61.5%). Both are **carried by name to slice 21** (C67 keeps them for C59's T8 guard cases).
- **New source-sink hits, read by hand:** pip has 1 new function, `operations/install/wheel.py:268 get_console_script_specs`, via `pathlib.Path.copy` at line 274. That line is `console = console.copy()` on a `dict[str, str]`, so **the label is wrong** (finding 2). borg has 34 functions, none new.
- **Evidence limit:** the oracle denominators did not change, because pip and borg use only ids `entry-set-1.yaml` already decided. The new entries can only add over-match. Recall does not exercise them.

## Limits

- **Finding 1, base-class over-reach (C44):** the `ctor`/`typed` shapes for `T.m` use every public subclass of `T`, including a subclass that overrides `m`. So `io.IOBase.read` fires on every `open(p).read()`, which the oracle files under `io.TextIOBase.read`. The meaning is right and source∩sink is unaffected, but the id is wrong and counts as over-match.
- **Finding 2, name-only method constructors (C44):** `$R.<m>(...)` matches for ANY `$R`, guarded only by a module import. This is the same family as the `sys.std*` mislabels, and it invented a source∩sink function in pip.
- Both findings grow with each classification slice that maps more member entries.
- **Judgement calls, kept as classified:**
  - `fcntl.ioctl` sink/reflection
  - `sys.set_int_max_str_digits` config/header
  - `genericpath.commonprefix` sanitizer/path-normalize ("character-wise, WRONG for containment")
  - `tempfile.mktemp` sink/file-write
  - `sys.pycache_prefix`, `builtins.breakpoint` and `sys.breakpointhook` sink/code-eval
  - `mmap.mmap.move` and `.resize` sink/file-write
- **Other limits:**
  - Popen objects assigned inside `try:` are not reached by `ctor`.
  - Scan time grows with the rules: about 10 minutes per corpus at several thousand rules if cost stays roughly linear.
  - `compose.py source-sink-calls` still depends on the hash seed (not used here).

## Next

Slice 14, "Classified: synchronous networking and mail" (2,682 items). Modules: `socket`, `ssl`, `http`, `urllib`, `ftplib`, `smtplib`, `imaplib`, `poplib`, `socketserver`, `wsgiref`, `xmlrpc`, `email`, `mailbox`, `mimetypes`, `ipaddress`, `webbrowser`, `netrc`. Removed modules: `nntplib`, `telnetlib`, `smtpd`, `cgi`, `cgitb`. The recommendation below puts a Gate 3 amendment of C44 first.

## Recommendation

**Re-steer: amend C44 at Gate 3 before slice 14.** Both findings are C44 precision problems, and each classification slice multiplies their points.
1. Build the subclass receiver set only from subclasses whose MRO resolves `m` to `T`, the same rule the oracle uses.
2. A method-constructor branch must require its receiver `$R` to be reached by a `ctor`/`typed` shape of the method's own class, or be dropped for generic names. It must never match its own right-hand side.

Current position: Slice 13 complete (router complete-slice recorded); slices 1–13 done, 14–21 open; Gates 1–4 approved.

Sources:
- evidence/slice-13.md
- 00-status.md (the slice 13 proof line, the C54 note and the "Slice 13 findings" note; the slice 12 proof line for the before figures)
- 04-slices.md (the Slice 14 row and `### Slice 14 interfaces`)
- commits fe5d6bf and 7d17285

Amend C44 at Gate 3 before Slice 14 (as recommended), or what should change?
