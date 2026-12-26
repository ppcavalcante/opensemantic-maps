# Threat model 3b: the Gate 3 amendment C69–C73 (sf-threat-model, 2026-09-24)

**MODELED.** The scope was C69–C73 only, judged under the C65 rule. The reviewer read the five C rows, `evidence/probe-5.md`, and § Threat model (TM1–TM14, C42 and C65) of 03-program-design.md.

The only boundary affected is B4 (corpus → Opengrep), for C72. No actor, entry point or asset is new, and there are **0 new threats**.

## Dispositions

- **C69: no security surface.** It changes only the pattern text generated from the repo-authored map. No corpus input reaches it, and editing the map needs local write access, which C65 treats as a recorded limit. The bare `M.N` shape finds more real call and reference sites and invents none: the `rmtree_x` decoy does not match (probe-5 § 1). Over-matching is a precision question, handled by T40, T25 and reading the hits.
- **C70: no security surface**, for the same reason. In a WRITE role, `$X.m` now also matches reads on purpose (T41).
- **C71: no security surface.** It removes the `import builtins` branches and the `builtins` method constructors, so it emits less pattern (T42).
- **C72: covered by TM5, with TM14 and C42 alongside.**
  - A pinned corpus file can now keep one rule running with no per-rule limit. That only makes the run slower: it does not run corpus code, escape confinement, corrupt an output, or hide or invent a site. The `limit.py` `SCAN_SECONDS` limit and session kill bound the run, and the corpus then stops with no TOTAL. `scan.sh` deletes old JSON first, so a killed scan cannot leave a stale or partial file for the next steps.
  - C72 also closes an integrity problem. Under the default 5 s timeout the engine reported a timeout error, dropped that rule's points on the file, and a recall number was still produced (5 borg rows, probe-5 § 2). With `--timeout 0`, those points are not dropped, and a runaway rule ends in a failed corpus.
  - One bound is lost: a single rule's memory growth on macOS. That falls under the accepted C42 risk, and C42's reason still holds, because the wall-clock limit ends every run. Go scans are unchanged (T43).
- **C73: no security surface.** It records an engine limit and emits nothing. The 6 missed borg rows still count against recall, so nothing is hidden. The rejected alternative would have labelled the backport module as stdlib, which is exactly the invented site C65 blocks.

## Adopted

TM5 is amended in 03-program-design.md (mechanism, location `scan.sh`, "old JSON deleted first", and verification T22 extended plus T43). T22 gains the case `make regress-python` with `SCAN_SECONDS=1`, which must print `error: <c>: scan failed` and no TOTAL. The main agent adopted this; the reviewer offered it as "verification only; not blocking".

## Limitations

This review uses design evidence only; no source was analysed. The engine's other per-file skips, such as the file-size limit and parse errors, are not changed by C69–C73 and were not modelled. Omitted threats: 0.
