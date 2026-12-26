## Delivered

Slice 5 changes docs only: `docs/DECISIONS.md` (the D24 amendment), `docs/BASELINES.md` (the new section `### Python surface: 3.10–3.15 union (2026-09-29)`), `CLAUDE.md` and `README.md`. No map, code or generated file changed: `git status --short -- maps rules tests coverage build tools Makefile` printed nothing before or after. No code changed, so no signature changed.

```diff
 CLAUDE.md, Current state
-22,396 surface symbols ... 2,198 mapped, 20,198 excluded, 0 unreviewed — into 2,439 rules
+23,134 surface symbols — 2,266 mapped, 20,868 excluded, 0 unreviewed — into 2,511 rules
 CLAUDE.md, Known limits
-(d) Surface gaps: `__import__` ... and `hashlib.scrypt` (not in typeshed's `hashlib.__all__`) ...
+(d) Surface gaps. Two remain: `__import__`; turtle's import-time `turtle.cfg` read
+    Resolved: ssl.wrap_socket, ssl.match_hostname, urllib.request.URLopener,
+    ssl._create_unverified_context, the _create_default_https_context hook;
+    `hashlib.scrypt` is an item (listed from 3.15; mapped crypto/kdf)
 (h) now also lists python-surface-gaps slice-3.md (12 calls) and slice-4.md (10 calls);
+    open for the user: slice-4 call 3
+(i) unlinked duplicate ids   (j) C8 private-module spellings   (k) folded-lineage added=/removed=
 README.md
-Python standard library, 3.14 + 28 removed modules | 22,396 | 2,198 | 20,198 | 0   (4,204 rules)
+Python standard library, 3.10–3.15 union          | 23,134 | 2,266 | 20,868 | 0   (4,276 rules)
```

## Proof

```text
(1) T53 crosscheck-static.py  in-scope names missing: 8 at 88fa712 -> 0 at HEAD
                              distinct names 125 {'mapped': 67, 'excluded': 39, 'not-in-surface': 19}
(2) make check                exit 0; --- passed=70 failed=0 no-fixture=0 ---
(3) unreviewed count          0
(4) BASELINES heading         0 before the edit -> 1 after
```

Of the 8 names that moved, 5 are mapped (`ssl.wrap_socket`, `ssl._create_unverified_context`, `ssl._create_default_https_context`, `_pickle.load`, `_pickle.loads`) and 3 excluded (`urllib.request.URLopener`, `urllib.request.FancyURLopener`, `importlib.abc.ResourceReader`). The same 19 out-of-scope names remain, each in its `crosscheck-names.md` category. The main agent reran (1)–(4) directly and got the same.

**QA:** VERIFIED. Every new number in the four docs traces to evidence. Three minor wording notes were left as they are: README L79, README L83, and BASELINES' "about 1.65 GB".

**Evidence limit:** recall and `source-sink` were not rerun, because this slice changes no map; the figures are slice 4's.

**The feature, against Gate 1 C3:**

```text
in-scope names missing       8 -> 0
unreviewed                   0   (surface 22,396 -> 23,134 items; 738 new, 0 gone)
recall (C3: >= 90%)          pip 92.3%, borg 93.4%, unchanged in slices 2-4
new source-sink hits         none (18 / 34, lists identical)
```

## Limits

These stay listed in CLAUDE.md:
- Known limits (h): the judgement calls from slice-3.md and slice-4.md are unconfirmed. Slice-4 call 3 is open: `ssl._create_unverified_context` is config/tls only, although it passes `certfile`/`keyfile` to `load_cert_chain`.
- Known limits (d): `__import__` and turtle's `turtle.cfg` read.
- Known limits (i)–(k): duplicate ids, C8 scope, lineage ranges.

## Next

All 5 slices are done. Merge branch `python-bundled-crosscheck` into `main` and push to `origin`, then discuss Java. 00-status.md: "After slice 5: merge to main, then discuss Java (user's instruction)."

## Recommendation

Complete. Gate 1 C3's measure holds (8 → 0, 0 unreviewed, recall ≥ 90%, no new `source-sink` hit), every committed id stays, and QA verified the docs. If you want slice-4 call 3 decided first, that is the one to re-steer.

Slice 5 complete (completion commit c2cb29f, proof-line commit 8b0cc97; qa=VERIFIED); Gates 1–4 approved; all 5 slices done.

Sources: evidence/slice-5.md (Changed files, The cross-check rerun, Doc changes, Figures, Witness, Direct witness, Reviews and verdicts); evidence/tdd-slice-5.md; git c2cb29f (--stat; CLAUDE.md, README.md, docs/BASELINES.md, docs/DECISIONS.md diff from 3af5f28); 01-product.md (C1–C4, C3); evidence/slice-2.md, slice-3.md, slice-4.md (regress, `source-sink`); 00-status.md.

Continue to merge into main and push, or what should change?
