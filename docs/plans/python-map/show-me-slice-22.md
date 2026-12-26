## Delivered

Slice 22 closes Phase 5. The whole map change is two `via` lines (C48). Everything else is hand fixtures, regenerated output and docs. Signatures are unchanged.

```diff
 maps/python.yaml    (the only two changed lines; role, facet, note kept, C67)
-  io.BufferedIOBase.read   via: [ctor, typed, import]
+  io.BufferedIOBase.read   via: [ctor, typed]
-  logging.Logger.info      via: [import]
+  logging.Logger.info      via: [ctor, typed]
 rules/python/poi-{sink,source}.yaml, tests/python/generated/  (generated)
```

- **Why these two:** they are the two C54 carries, below 90% precision at >= 10 points. `io.BufferedIOBase.read` was at pip 33.3% and borg 27.1%, and `logging.Logger.info` at borg 61.5%.
- **Hand fixtures keep C59's guard cases:**
  - `poi-source.py` L46/L60 lose `io-BufferedIOBase-read`.
  - `poi-source.guard.py` L14 and `poi-sink.prefix.py` L9 now assert that no point fires.
  - Each guard file gains one positive line through a `via: import` entry that stays: `f2` `x.readlines()` and `g2` `lg.critical(m)`. Without one, the engine reports "No unit tests found", and that counts as a failure.
- **Docs, six files (374 insertions, 42 deletions):**
  - D24 "The Python map" in `docs/DECISIONS.md`;
  - the Phase 5 baseline in `docs/BASELINES.md`;
  - §9a in `docs/ENGINE-NOTES.md`;
  - `CLAUDE.md`: current state, Next, and Known limits (a)-(h);
  - `README.md` (Status, Python recall table, quick start) and `docs/TOOLING.md`, added as the user-requested deviation recorded in `00-status.md`.

## Proof

```
tdd  poi-source.py        red "missed lines: [47, 61]" (6/7) -> green 7/7
tdd  poi-source.guard.py  red "missed lines: [14]"     (0/1) -> green 2/2
tdd  poi-sink.prefix.py   red "missed lines: [9]"      (0/1) -> green 1/1
T28  build/coverage.py --list unreviewed -> 0 (642/642 packages)
     make check       -> exit 0; passed=70 failed=0
     make oracle-test -> Ran 148 / OK (sf-implement)
T29  make regress     -> exit 0; pip recall 92.3% prec 93.2%
                                 borg recall 93.4% prec 91.3%
T32  per-entry recall.py, via: import >= 10 points -> 0 below 90%
     (lowest pip re.Pattern.search 90.9%)
C48  recall lost: pip 1236 -> 1236; borg 1273 -> 1268 (93.7% -> 93.4%)
     borg precision 88.8% -> 91.3%
     source-sink pip 18, borg 34: function sets identical before/after
scan pip 85.67 s (4.8%), borg 181.04 s (10.1%) of SCAN_SECONDS 1800
```

borg gained 2 points, both read by hand and both correct: `archiver/__init__.py:172` and `:503`, `logging.getLogger(...).info(...)`. The oracle agrees.

**Reviews: qa=VERIFIED on round 2.**
- Round 1 FAILED on one number: BASELINES said 26 removed modules, but the surface marks 28 (the 26 plus `binhex` and `_msi`).
- That was fixed in BASELINES and D24. The main agent had already fixed README and CLAUDE.md.

**The feature against its Gate 1 bar (C2, C9):**
```
every symbol classified -> 22,396: 2,198 mapped, 20,198 excluded, 0 unreviewed
recall >= 90% EACH      -> pip 92.3%, borg 93.4% vs the mypy oracle (map alone)
# nosec floor beside it -> pip 0/0 (no markers), borg 15/28 (54%)
```

**Evidence limit:** every id pip and borg use was decided in entry-set-1 (slice 7). So the corpora cannot confirm any label decided after entry-set-1; only fixtures and `go.yaml` citations check those.

## Limits

- **"In seconds":** the README tagline and CLAUDE.md's end state still say a map comes back "in seconds". The Python scans take 85-181 s wall time. This was left as is, for you to decide.
- **Python Known limits in CLAUDE.md, carried and not fixed:**
  - (a) method-constructor branches are name-only;
  - (b) the C76 guard suppresses a same-receiver rebind (0 sites lost);
  - (c) `open()` reaches `typing.IO` even for a literal binary mode;
  - (d) surface gaps: `__import__`, `hashlib.scrypt`, turtle's `turtle.cfg` read;
  - (e) label inconsistencies not reconciled;
  - (f) `mailcap.findmatch` rests on the classifier's recall;
  - (g) per-rule scan cost on a quiet machine not measured (worst was 423 s, 23.5%);
  - (h) the judgement calls from slices 13 and 15-21 remain unconfirmed.
- **Left as is:**
  - C59 in `04-slices.md` and the T8 comments at `tests/tools/test_lang_python.py` L293-303 still name the old `via`.
  - CLAUDE.md's "28 modules removed since 3.11" is loose wording for `tkinter`: only `tkinter.tix` was removed.

## Next

No slice remains, so the feature is complete. The branch `python-map` is pushed to origin and not merged into `main`; merging is your call. The CLAUDE.md "Next" options, none chosen yet:
1. Python follow-ups: a third corpus that uses ids decided after entry-set-1, framework maps, the shape fixes (a)-(c), and the comparison with the bundled Python rules, which was never done.
2. More Go frameworks.
3. Map-only recall of framework request objects.

## Recommendation

Complete. Both parts of the Gate 1 bar are met on each corpus, T28/T29/T32 pass, the source-sink sets are unchanged, and the review is qa=VERIFIED. Before merging, decide whether to keep the "in seconds" tagline.

Slice 22 complete (router complete-slice recorded with qa=VERIFIED); slices 1-22 done; Gates 1-4 approved; `router check` shows every gate approved, every slice checked with its proof line, and an empty findings list.

Sources: evidence/slice-22.md; 04-slices.md (Slice 22 row and interfaces); 00-status.md (slice 22 proof line, README/TOOLING deviation); 01-product.md (C2, C5, C9); docs/BASELINES.md Phase 5; docs/DECISIONS.md D24; CLAUDE.md; README.md Status; commits e1d44ec, 3203546.

Accept Phase 5 as complete and merge `python-map` into `main`, or what should change?
