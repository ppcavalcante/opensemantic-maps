# Research 2: web-storage globals in Node.js, and the bundled-rule count (2026-10-08)

Measured by the main agent on 2026-10-08, after Gate 1 QA round 1 (findings F1 and F2 in `gate-1-qa.md`).

## Q1. Does Node.js provide `localStorage`?

Yes. On this machine, Node v26.7.0 reports each of these names as present (`unset NODE_OPTIONS; node -e 'console.log([...].map(n=>n+":"+(n in globalThis)).join(" "))'`):

```text
localStorage:true sessionStorage:true navigator:true fetch:true WebSocket:true
```

Reading `localStorage` with no options prints:

```text
ExperimentalWarning: localStorage is not available because --localstorage-file was not provided.
```

So `localStorage` is an experimental Node global that needs a file path to be usable.

The Gate QA reviewer also found `localStorage` declared in `@types/node` 22.19.19 and 26.x (`web-globals/storage.d.ts`). The main agent did not re-check that file.

Effect on Gate 1: under C13, `localStorage` and `sessionStorage` are Node-provided globals. They belong in this map, not in the browser-only examples.

## Q2. How many bundled JavaScript/TypeScript rules are there?

At rules commit `f0a382de` (`git -C ../opengrep/tests/semgrep-rules rev-parse --short HEAD`), counting rule files with either extension, `find ../opengrep/tests/semgrep-rules/<lang> \( -name '*.yaml' -o -name '*.yml' \)`, and rule ids with `grep -hE '^  - id:|^- id:'`:

| directory | rule files | rules |
|---|---:|---:|
| javascript | 173 | 182 |
| typescript | 30 | 30 |
| total | 203 | 212 |

The first count used `*.yaml` only and missed 5 `*.yml` files under `typescript/aws-cdk/security/`.
