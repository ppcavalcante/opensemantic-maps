# Gate 1 QA
## Verdict
READY
## Questions and findings
Blocking: none.

Resolved since the last round (QUESTIONS: G1Q-4, G1R-1, G1R-2):
- G1Q-4 by C13 (01-product.md:17, `user answer, Gate 1 grilling Q8`). Every stream URL PHP itself provides is a surface name, decided as an entry or as an exclusion with a reason. The URLs are its built-in wrappers and the `php://` targets. Membership now follows what PHP provides, as for every other kind of name (D8, D12). C10 (:14) says "Amended by C13". C11 (:15) defers only enumeration and matching, "of C10 and C13".
- G1R-1 by commit 8835ddc. Success metric 1 (:26) says "the stream URLs PHP provides (`php://input`, `http://`, `phar://`, …)" and cites C13. The Announcement (:38) says "stream URL". Both match C13.
- G1R-2 by commit 3691348. C1 (:5) says "Amended by C9". C4 (:8) says "Amended by C10, C12". This follows the precedents (js-map C6 "(2) amended by C114"; express-map C9 "Amended by C29").

Non-blocking observations (no change required for READY):
- O-1 (main agent, optional): C11's decision source reads "technical detail of C10". Its question names C10 and C13. Since C13 amends C10, the source is still true. "of C10 and C13" would match the question.
- O-2 (none): C4 does not list PHP's ini directive names (`allow_url_include`) or stream-context option keys (`verify_peer`) as a kind of name. They stay values passed to mapped functions (`ini_set`, `stream_context_create`). The precedent is JavaScript Known limits (c), where options-literal keys are a form, not surface names. This is a consequence of C4's closed list, not an open choice.

## Checked dimensions
- Subject completeness, readable paths, freshness: Pass. HEAD is 8835ddc. 01-product.md has no working-tree change (`git diff --stat HEAD` is empty). The only plan change in the working tree is 00-status.md: Gate 1 is in progress, and loop history was added. `git log -p 7c411d2..8835ddc` shows exactly the edits the packet describes: the C1/C4 pointers, C10's pointer, C11's "and C13", the new C13 row, metric 1 and the Announcement. The plan has no evidence, research or mockup files. `router check --plan-root docs/plans/php-map` returned `"findings":[]`.
- Clarification inventory: Pass.
  - C1–C13 have stable IDs. Each class is `user clarification` or `current-Gate decision`, each status `resolved` or `deferred`. The owner is Gate 1 and the target is none or Gate 2. No row is `open`.
  - Every resolved row (C1, C2, C4, C5, C9, C10, C12, C13) has a selected value and cites `user answer, Gate 1 grilling Q1–Q8`.
  - Every QA-raised row names its question: G1Q-1 to G1Q-4.
  - The amendment chain is marked both ways: C1←C9, C4←C10/C12, C10←C13.
- Deferrals to Gate 2: Pass. C3, C6, C7, C8 and C11 are each `current-Gate decision`, `deferred`, Gate 1 → Gate 2, with an empty selected value, and name their parent row:
  - C3: the latest-8.x pin and per-version enumeration. C9's "which extensions qualify" also leans on it.
  - C6: the corpora.
  - C7: the oracle.
  - C8: the floor marker.
  - C11: enumerating and matching stream URLs.

  The js-map/express-map form is the same. Each deferral is technical. Since C13, C11 no longer carries a scope choice.
- Product language: Pass. Technical names appear only in deferred rows' candidates and in the Problem's measurement citation. Otherwise they are the PHP names a reader writes (`$_GET`, `php://input`, `$argv`), as in the precedents.
- Problem (:18–23): Pass. The user problem is posed as the reader's question. I re-measured the bundled-rule figure read-only at f0a382de with `git --no-replace-objects ls-tree -r --name-only` under php/, counting `.yaml`/`.yml` files: lang 34, laravel 11, wordpress-plugins 11, symfony 3, doctrine 2, so 61 files. `grep -cE '^  - id:|^- id:'` over their blobs gives 61 rules. The stream-URL clause agrees with C10/C13. The bundled rules contain the same idiom (`php/lang/security/injection/tainted-exec.yaml:31`, `tainted-callable.yaml:30`: `file_get_contents('php://input')`). The question includes "the network". C13's `http://`/`ftp://` now put network reach through file functions inside the surface.
- Success metric (:24–29): Pass. There are four checks, each with a measurer and a number. They match C5 and its precedent, js-map C6 as amended by C114.
  - Check 1 defines the surface over C1, C2, C4, C9, C10, C12 and C13.
  - Check 2 states that the overlay is not independent. Map-alone recall and the floor are reported, not deciding.
  - Check 3 and check 4 are measurable as in js-map.
  - Whether the C7 oracle can report uses of stream URLs, superglobals and constructs is a Gate 2 matter (C7, C11). js-map's events were handled the same way.
- Consistency among the rows, Problem, Non-goals and Announcement: Pass.
  - C9 matches the Non-goal at :32 ("never shipped with PHP 7.4 or later"), metric 1 and the Announcement ("every extension bundled with it, from PHP 7.4 through the latest 8.x").
  - C12 matches metric 1 and the Announcement ("superglobal and predefined variable").
  - C13 matches metric 1 ("stream URLs PHP provides") and the Announcement ("stream URL"). The Announcement's "starting with … the `php://input` stream" names one example, not a limit.
  - The constants Non-goal follows C4. The Hack/HHVM Non-goal follows C1. The vocabulary Non-goal follows CLAUDE.md's Working agreements.
  - The framework rule directories stay out of the cross-check's scope (:31), as in js-map.
- Red Team (:42): Pass. "sf-red-team: not triggered — Gate 1 has no plan to challenge". The reason is recorded, as in both precedents (js-map :46, express-map :39).
- Gate 2, Gate 3 and Gate 4 dimensions: not applicable.

## Limitations
- User answers are taken from their rows, which the protocol makes the deciding source. No grilling transcript was read.
- The stream-wrapper examples in C13 and the PECL-move history in C9 come from the PHP manual as the authors know it. There is no research artifact behind them. Gate 2 (C3, C11) must enumerate both from a pinned source.
- The bundled rules were read from git objects at f0a382de in ../opengrep/tests/semgrep-rules. They lie outside the repository and cannot be tracked.
- 00-status.md was read as context but not tracked, because the helper refuses it as machine state. It supplies no decision.
- The previous gate-1-qa.md was read as round history, not as evidence. The helper refuses to track it.
- SMTC was unhealthy per the packet, so only native tools were used. Gate 1 needs no source analysis.
