# Research 3: JavaScript/TypeScript lint-suppression markers (C9), 2026-10-08

Gathered by `sf-research` on 2026-10-08 (verdict ANSWERED). That agent has no write tool, so the main agent wrote this file from its returned findings. The decision it serves is C9 in `01-product.md`: which marker the recall floor counts. The comparable markers elsewhere are Python's `# nosec` and Java's find-sec-bugs suppressions.

## Answer

Count ESLint disable directives that name an eslint-plugin-security rule (`security/<rule>`), limited to the plugin's rules that target Node built-ins (Q2). The marker names the rule, so a suppression ties to one API, as `# nosec` does.

- **Secondary markers:** `nosemgrep`/`noopengrep` and `njsscan-ignore:` can name rules, but their ids only mean something against one ruleset.
- **Exclude:** `//NOSONAR`, which names no rule, and a bare `eslint-disable*` with no rule list, which silences every rule.
- **Still unmeasured:** which markers actually occur in the pinned corpora. It is measured once the corpora are chosen (C7).

## Q1. Inline suppression syntax

- **ESLint** (https://eslint.org/docs/latest/use/configure/rules, documented):
  - Block form: `/* eslint-disable */` … `/* eslint-enable */`, optionally naming rules, for example `/* eslint-disable no-alert, no-console */`.
  - Line forms: `// eslint-disable-line`, `// eslint-disable-next-line`, `/* eslint-disable-next-line */`, `/* eslint-disable-line */`.
  - Plugin rule form: `foo(); // eslint-disable-line example/rule-name`. For this plugin that is `// eslint-disable-next-line security/detect-child-process`.
  - An optional reason can follow `--`.
  - The rule name is optional; with no list, the directive disables every rule.
- **njsscan** (https://github.com/ajinabraham/njsscan README): "You can suppress findings from javascript source files by adding the comment `// njsscan-ignore: rule_id1, rule_id2` to the line that trigger the findings." The comment names rules and goes on the same line.
- **Semgrep** (https://docs.semgrep.dev/ignoring-files-folders-code): "Define an inline comment, followed by the word `nosemgrep`, at either the first line or the line preceding the potential match." A rule form is `nosemgrep: <namespaced-rule-id>`, comma-separated for several. The rule name is optional.
- **Opengrep** (`src/reporting/Nosemgrep.ml` on **main**):
  - The marker words are `nosem`, `nosemgrep` and `noopengrep`, plus a custom word given with `--opengrep-ignore-pattern`.
  - Ids are optional and follow `[:=]`.
  - The comment goes on the same line or the line before.
  - UNCONFIRMED at the pinned engine commit `43622ac0b`.
- **SonarJS** (https://docs.sonarsource.com/sonarqube-server/quality-standards-administration/managing-quality-gates/tracking-inline-comments): "Issue suppression on a specific line is possible in most languages by using the `//NOSONAR` comment". It names no rule.

## Q2. eslint-plugin-security rules (v4.2.0, 2026-10-01)

Sources:
- the README: https://github.com/eslint-community/eslint-plugin-security/blob/main/README.md
- the rule files under `rules/` at main, which matches 4.2.0 per the CHANGELOG

There are 15 rules. Eight target a Node built-in or global in Gate 1 scope:

| rule | target |
|---|---|
| detect-buffer-noassert | `Buffer` read/write methods with `noAssert` |
| detect-child-process | `child_process` / `node:child_process`, and non-literal `exec()` |
| detect-eval-with-expression | global `eval` with a non-literal argument |
| detect-new-buffer | `new Buffer(non-literal)` |
| detect-non-literal-fs-filename | `fs`, `node:fs`, `fs/promises`, `node:fs/promises` (plus `fs-extra`, which is out of scope) |
| detect-non-literal-regexp | `RegExp(variable)` |
| detect-non-literal-require | `require(variable)` |
| detect-pseudoRandomBytes | `pseudoRandomBytes()`, matched by name only (crypto) |

`detect-unsafe-regex` is borderline: it is a ReDoS check on regex literals and `RegExp`.

The other six are not about a Node built-in:
- detect-bidi-characters
- detect-invisible-characters
- detect-disable-mustache-escape
- detect-no-csrf-before-method-override (Express)
- detect-object-injection
- detect-possible-timing-attacks

## Q3. Maintenance

The npm registry (https://registry.npmjs.org/eslint-plugin-security) gives `dist-tags.latest` as `"4.2.0"`. Publish dates:

| version | published |
|---|---|
| 4.2.0 | 2026-10-01 |
| 4.1.0 | 2026-09-27 (the CHANGELOG says 2026-09-16) |
| 4.0.1 | 2026-06-12 |
| 4.0.0 | 2026-02-19 |
| 3.0.1 | 2024-06-14 |

The plugin is maintained under the eslint-community organisation.

## Limitations

- The rule source and the Opengrep regex were read through a summarising fetch.
- The exact `fs` function list (`utils/data/fsFunctionData.json`) is UNCONFIRMED.
- The Opengrep marker words are UNCONFIRMED at the pinned commit.
