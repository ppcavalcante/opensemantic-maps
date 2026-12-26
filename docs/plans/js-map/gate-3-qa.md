# Gate 3 QA
## Verdict
READY

## Questions and findings
None blocking. G3-117-1 through G3-117-5 and N1 are resolved.

Non-blocking note N2: T90e's `l.url` case (`type Lit = http.IncomingMessage & { url: string }`) resolves to an intersection property. That property carries two declarations: the type literal's and `http.IncomingMessage.url`. The case therefore also meets the multiple-declaration exclusion, so it does not test the type-literal check on its own. This is harmless as specified. A type-literal member can only meet a Node owner through such an intersection, so every reachable type-literal case is already excluded by the multiple-declaration rule.

## Checked dimensions
- Subject completeness and freshness: pass. All six relied-on files were tracked and read (03, 01, 02, 04, evidence/slice-11.md, verdaccio's `express-serve-static-core/index.d.ts`). Scope is `git diff 0927149 -- 03-program-design.md`.
- C117 row well-formed: pass. It has a stable ID; class user clarification; status resolved; owner Gate 3; target none.
- C117 precision: pass. The positive case is a `--deps` interface member signature whose name a Node owner on the receiver's base chain also declares (C63 order). The no-site cases are listed explicitly: type literal, `declare class` member, more than one declaration, class member with a body, and corpus-declared member.
- Decision source: pass. Q32 is cited for the Node sites, and gate-3-qa G3-117-1, G3-117-2 and N1 for the scope, membership and exclusions (G3-117-5 resolved).
- Oracle Returns and Checks lines agree with C117: pass. Returns says "a `--deps` interface member that a Node base type also declares", and Checks lists T90e.
- Effects line and C24 invariant line: pass. Membership for a C117 use is decided on the Node member's own declaration in the pinned typings (C99 (2)(c) analogue), so 02 C24 is not contradicted (G3-117-1 resolved).
- Consistency with C38, C42, C53, C63: pass.
- C99 (4) deciding denominator: pass. Framework sites are left out whatever their id, and C118 (2) checks pm2 2438 and verdaccio 800 as unchanged.
- C109 and C111 (7)(d) crediting: pass. Credit is one-to-one by id, file and line against any oracle site line.
- No contradiction with 01 or 02: pass.
- T90e covers every distinct promise of C117: pass.
  - A `--deps` interface member gets a site: `req.url`, `req.method`, each with `#framework`.
  - A class member with a body gets none: `Srv.listen`.
  - A `declare class` member gets none: `Srv2.listen`.
  - A type-literal member gets none: `l.url` (see N2).
  - A member with more than one declaration gets none: `w.url`.
  - A corpus-declared member gets none: `m.url`.
- Motivating uses survive the exclusions: pass. In the verdaccio typings, `method` (:650) and `url` (:662) are each declared once in `interface Request` (:407), and `headersSent` (:932) once in `interface Response` (:695).
- Repository evidence: pass. sf-impact is marked not triggered, with the reason and the grepped readers (G3-117-3 resolved).
- Red Team disposition: pass. sf-red-team is recorded as not triggered for C117, with a reason, in 03's Repository evidence and in 04's C118 (6).
- Invariant line forms: unchanged in form; the amended C24 line is accurate.
- Gate 1, 2 and 4 stage-specific dimensions: not applicable.

## Limitations
- SMTC was reported UNHEALTHY. Native reads only; `jsmap.js`'s site-emission code was not read. No tests, scans or oracle runs.
- Scope was the narrow C117 diff. Unchanged approved content of 03 was not re-reviewed.
- C117's added framework sites enter regress recall's framework share (C38). Their effect on slice 13 is not measured here.
