# Feasibility 1: the PHP bars before any classification (php-map slice 7; C98, C115)

`evidence/feasibility.py` on 2026-11-20, right after the witness of record's `make regress-php`
(stage a, 04:44:23–04:46:39 CET; real 136.09 s; load averages 5.94 / 7.02 / 6.58 before, 28.02 / 14.17 /
9.39 after; exit 0; logs in `scan-results/php-map/w7/`). Engineering's earlier run (real 109.47 s,
`scan-results/php-map/w7-eng/`) printed the same 9 lines: its output, first written to a
scratch file, was copied in fix round 1 to `scan-results/php-map/w7-eng/php-feas.txt`, and `cmp`
finds it byte-identical to the witness's `scan-results/php-map/w7/php-feas.txt`. The regress ran the committed seed map
(`maps/php.yaml`, 13 entries) and its rules under the committed `FORMS`
(`literal/literal/guards-off`, C135), stamped by `feasibility.py --stamp` just before it. The
claimed-shape share is slice 6's synthetic scan (C115), read from `evidence/slice-6.md`.

This is a recommendation. You decide GO or STOP (C98).

## The lines, as printed

```
feasibility freshrss map 149/149 (100.0%)
feasibility freshrss +overlay 149/149 (100.0%)
feasibility freshrss claimed-shape share 7133/7872 (90.6%)
feasibility freshrss partial-parse 9
feasibility cacti map 172/173 (99.4%)
feasibility cacti +overlay 173/173 (100.0%)
feasibility cacti claimed-shape share 19788/19865 (99.6%)
feasibility cacti partial-parse 0
feasibility forms literal/literal/guards-off
```

The regress beside them: oracle 21.8 s and 98.9 s, scan 1.9 s and 7.9 s (FreshRSS, Cacti);
`source-sink` 0 functions on both, map alone and +overlay. Slice 5's witness of record gave the
same four recall lines under the regex forms (slice-5.md).

## What each number is, and the bars it bears on

- **map**: the seed map's recall without the overlay. recall.py's `map TOTAL` line: of the
  oracle's sites of the 13 mapped ids, outside test files and the counted categories, those a
  point of the map's own rules covers (credit per line). No numeric bar: C5 (2) and Gate 1's
  goal 2 have map-alone reported beside +overlay, with the phpcs floor as its weaker check. The
  floor is `0/0 (no markers in scope)` on both corpora (the regress), so it bears on nothing.
- **+overlay**: the same, with the per-project overlay built from the oracle's receiver facts
  (D21). recall.py's `+overlay TOTAL`. **Bar: at least 90.0% on each corpus** (C5 (2); Gate 1
  goal 2), decided in slice 17, and watched from slice 8 on (C103: a value under 90.0% opens a
  `- watch:` line). The overlay comes from the oracle that scores it, so it is not independent.
- **claimed-shape share** (C115): of the oracle's sites, those slice 6's synthetic map finds
  map alone. That map maps every surface row with a generator form, one label each, under the
  committed `FORMS`. The denominator is recall's: the sites of every id outside test files and
  outside recall's skipped and counted categories (80 and 971 literal-path include sites are
  `skipped literal`). So it is the share of those sites in a shape the generator writes,
  independent of any classification. `feasibility.py` takes slice-6.md's `- synthetic recall:`
  line only if:
  - its `- synthetic:` line names the committed `FORMS`;
  - slice 6's log scored it against an oracle TSV with the same sha256 as this regress's
    (FreshRSS `6845476f…`, Cacti `f250077a…`), in a scan that exited 0 with 0 rule parse errors;
  - the synthetic rules' manifest holds today's `build/` and surface digests, and the recall
    file the scan of those rules wrote holds the same TOTAL.

  It is an average over all ids, not a bound for a subset. A classified map scores over the
  sites of its own mapped ids, and a subset can sit far below the average: group 12 on FreshRSS
  is 1.4% (the table below).
- **partial-parse**: the number of distinct files with a `PartialParsing` error record in the
  regress's `scan.json`: files the engine parsed only in part, so a construct in the unparsed
  part gives no point (03 Least confident 5, C63). It equals feed's `partial parse:` line (one
  record per file).
- **forms**: `build/lang/php.py`'s committed `FORMS`, the C46 fallback taken (below).

The time bars: C46 and C112 put Cacti's synthetic scan at no more than half its limit, and
C137 set that limit to 3,600 s (bar 1,800 s). Slice 6's witness of record measured 1,110.4 s
(61.7% of the bar) and FreshRSS 725.4 s against its 900 s half-limit. C103 opens a time watch
for any regress value over half its limit. Here the largest is Cacti's oracle, 98.9 s of 1,800 s.

## The C46 fallback taken (C135)

All of C46's fallbacks but the last resort: guards dropped, free functions to their literal
spellings, method names literal. One alternation rule per role, which would be a STOP (C112), was
not needed. The exceptions:
- `language.exit` and `Core.exit` keep the `$F(...)` + `(?i)^exit$` form, and `Core.die` is
  refused (C139);
- the overlay keeps case-insensitive method names (C138).

The measured recall cost of each step is in slice-6.md, "Recall cost of each fallback":
- 0 on both corpora once C139 fixed `exit`/`die`.
- The cost of literal method names, a call written in another letter case, is not measured:
  neither corpus has one (slice-6.md Limits 2).
- The cost of dropping the guards on Cacti is not measured: run 1 was killed (Limits 6, 7).

## The partially parsed files

FreshRSS, 9 (each error's line read):

| File | Line | What the engine does not parse |
|---|---|---|
| `app/install.php` | 554 | `<?= _t('gen.short.damn') ?></span> <?= _t('install.bdd.conf.ko'), …`: a multi-argument short echo |
| `app/layout/aside_feed.phtml` | 152 | `<?= $f_active_class, $mute_class, $error_class, $empty_class ?>` |
| `app/views/index/global.phtml` | 107 | `<?= $error_class, $empty_class, $mute_class ?>` |
| `app/views/subscription/index.phtml` | 68 | the same |
| `app/views/stats/idle.phtml` | 41 | the same |
| `app/views/auth/index.phtml` | 18 | `<?= … ? ' selected="selected"' : '', …`: a multi-argument short echo |
| `app/views/helpers/extension/configure.phtml` | 17 | `<?= _t('gen.short.by_author'), ' ', $this->extension->getAuthor() ?>` |
| `app/Models/ViewMode.php` | 7 | `final readonly class FreshRSS_ViewMode {` (probe-1 §8 found `readonly` classes partial) |
| `app/Models/Themes.php` | 191 | `self::ICON_EMOJI, => …`: a `match` arm with a trailing comma |

Seven are the multi-argument short echo that probe-2 §1 found makes a file partial. Cacti has none.

## The bars, per corpus

The misses below were read from slice 6's `synthetic/<corpus>/recall-map.txt` (per id) and by
joining its `poi.jsonl` with this regress's `oracle.tsv` per (id, file, line) outside `tests/`
(scratch script). The join does not skip what recall skips: recall leaves 80 and 971 literal-path
include sites out (`skipped literal`), and the join counts them as misses, so the
`include`/`require` ids are left out of its counts below. Each line quoted was read in the
corpus.

Recall by classification group (`class-groups.tsv`), from the same synthetic `recall-map.txt`
rows. The sums equal the claimed-shape lines.

| Group | FreshRSS | Cacti |
|---|---|---|
| 8 request input and process | 954/981 (97.2%) | 4812/4825 (99.7%) |
| 9 output | 2645/2878 (91.9%) | 5592/5592 (100.0%) |
| 10 files and streams | 482/492 (98.0%) | 1472/1479 (99.5%) |
| 11 network and URLs | 88/88 (100.0%) | 214/216 (99.1%) |
| 12 databases | 6/414 (1.4%) | 81/91 (89.0%) |
| 13 crypto and randomness | 77/77 (100.0%) | 144/144 (100.0%) |
| 14 parsing, serialization and XML | 437/478 (91.4%) | 978/1009 (96.9%) |
| 15 everything else | 2444/2464 (99.2%) | 6495/6509 (99.8%) |

### FreshRSS

- **+overlay ≥ 90.0%: looks reachable, with one cause outside classification.** The seed is
  149/149. The synthetic map alone, every row with a generator form mapped, is 7133/7872 (90.6%). Of its 739 misses:
  - **`language.echo`, 233** (2259/2492 found): 231 are in the 7 short-echo files above
    (`install.php` 103, `aside_feed.phtml` 58, `subscription/index.phtml` 20,
    `auth/index.phtml` 17, `index/global.phtml` 14, `stats/idle.phtml` 12, `configure.phtml`
    7). No map or overlay rule can reach them: the engine does not parse them. The other 2 are
    one-line `echo "…$username\n";` statements (`cli/actualize-user.php:54`, `:59`); their
    cause was not followed.
  - **PDO, about 400**: `PDOStatement.bindValue` 122, `.execute` 58, `.errorInfo` 57,
    `.rowCount` 32, `.fetchAll` 16, `.fetch` 7, and `PDO.errorInfo` 74, `.commit` 11,
    `.rollBack` 9, `.beginTransaction` 8, `.inTransaction` 8. The receivers are `$this->pdo`, a
    property typed `Minz_Pdo` (a project subclass of `PDO`, `lib/Minz/ModelPdo.php:28`), and
    `$stm = $this->pdo->prepare(…)` (`app/Models/CategoryDAO.php:15-19`). The map's typed
    forms name `PDO`, not a project subclass. This is why group 12 is 1.4% map alone.
  - **The rest, about 100**: `Core.Exception.getMessage` 24 on `catch (Minz_Exception $e)`
    (`extensionController.php:156`); `dom.DOMElement.getAttribute` 10 on a `foreach`
    variable (`app/Models/Entry.php:342`); `date.DateTime.modify` 8; and other `dom`, `SPL`
    and `date` members on untyped or subclass receivers.
  - **The overlay's reach, estimated, not measured.** For 498 of the 507 non-echo misses (my
    join), the oracle has a receiver fact of the id's class in that file (`#fact receiver
    app/Models/CategoryDAO.php $stm PDO.PDOStatement`, `… $this->pdo PDO.PDO`). Those facts
    are what the overlay builds rules from. The seed's overlay reached every `$this->pdo` call
    of its three PDO methods (slice-5.md, C133). If the overlay reaches them all, a fully
    mapped FreshRSS would be about (7872 − 233 − 9)/7872 = 96.9% +overlay.
  - **The tight case**: the 231 short-echo sites stay misses with the overlay. `echo` alone
    is 2259/2492 (90.6%) and group 9 is 91.9%. A classified map whose mapped sites were mostly
    `echo` would sit just over 90.0%; every well-found mapped id raises it.
- **Map alone, reported**: 100.0% with the seed. A classified map's FreshRSS map-alone will
  fall well below that once `PDOStatement` and the other DAO calls are mapped (group 12 is
  1.4% map alone). That is a reported number, not a bar.

### Cacti

- **+overlay ≥ 90.0%: looks reachable, with a wide margin.** The seed is 173/173. The synthetic
  map alone is 19788/19865 (99.6%), 77 misses:
  - `Core.Exception` 8: `throw new LogicException(…)`, `new RuntimeException(…)` and project
    exceptions (`lib/CactiEmailChannel.php:43`, `lib/CactiMailerTransport.php:40`). The
    oracle counts the constructor under the class that declares it, `Exception`. A point lands
    under the subclass's own id (`SPL.LogicException`), or under none for a project class, so
    recall credits none.
  - `dom.DOMNodeList.item` 10, `.length` 5, `DOMDocument.getElementsByTagName` 4,
    `DOMDocument.saveXML` 3, `date.DateTime.format` 6, `.modify` 4, `SPL.SplFileInfo.getFilename`
    3 and others: receivers from a parameter, a `foreach` over an iterator
    (`poller_maintenance.php:562-569` `$fileInfo`), or a chain
    (`poller_maintenance.php:1137` `->setTimestamp($last)->setTime(0,0,59)->modify(…)`).
  - Group 12, 10: 7 `PDO` calls on `$db_conn`, an untyped parameter, and 3 `PDOStatement`
    calls on its `prepare` result, all in `lib/database.php` (`:1450` is the seed's one
    map-alone miss).
  - For 65 of the 82 misses of my join, the oracle has a receiver fact of the id's class in
    the file.
- **Map alone, reported**: 99.4% with the seed. The synthetic map alone is 99.6%.
- **Time**: the seed's scan took 7.9 s. The synthetic scan, an upper bound for any classified
  map under these forms (slice-6.md Limits 5), took 1,110.4 s of its 1,800 s bar at load 10-25.
  This looks reachable. It follows other users' load (C137, slice-6.md Limits 1): a busier
  machine can take a large role over the bar.

## Risks the numbers do not settle

- **FreshRSS's short-echo files.** 231 `echo` sites the engine cannot parse stay misses with or
  without the overlay. They are 2.9% of FreshRSS's oracle sites. Their weight in the +overlay
  ratio depends on how many other mapped sites slice 9 and the rest add. A fix is outside
  classification: count `PartialParsing` files apart in recall (probe-2 §1, C63 already asks
  this of the rule tests) or pin the engine to one that parses `<?= a, b ?>`.
- **The overlay's reach on FreshRSS's DAO layer is not measured.** The estimate above rests on
  the oracle's facts existing, not on rules built from them matching. Slice 12 (databases)
  measures it, and the C103 recall watch opens from slice 8 on if +overlay falls under 90.0%.
- **Map-alone recall on FreshRSS will drop** once the DAO calls are mapped. It has no bar, but
  it will be the number beside +overlay at slice 17.
- **Scan time.** The time watch carries over from slice 6 (C137).
- **The share is per id once.** The synthetic map gives every row one label. A classified
  entry with several labels makes several rules of the same shape (slice-6.md Limits 5), so
  its recall per site is the same.

## Recommendation

verdict: GO
Why: the +overlay bar is reachable on both corpora. The seed scores 100.0% on both. The
synthetic map, every row with a generator form mapped, scores 90.6% (FreshRSS) and 99.6% (Cacti) before the overlay.
For 498 of FreshRSS's 507 non-echo misses, the oracle holds the receiver fact the overlay builds
from. The time bar held (1,110.4 s of 1,800 s). The one cause classification cannot change is
FreshRSS's 231 `echo` sites in 7 partially parsed files: 2.9% of its sites, and enough to sit
`echo` alone at 90.6%. It is a margin to watch from slice 9, not a reason to stop before slice 8.
