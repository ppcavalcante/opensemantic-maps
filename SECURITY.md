# Security policy

## Reporting a vulnerability

Report a vulnerability in this repository's own code or data (the tools in
`tools/` and `build/`, the Makefile, the maps and the rules generated from them)
through GitHub's private vulnerability reporting:

<https://github.com/ppcavalcante/opensemantic-maps/security/advisories/new>

That form reaches the maintainer only, and no email address is needed. Please
do not open a public issue or pull request for a vulnerability until it has
been fixed.

A useful report says what is affected (a file and a commit), what an attacker
can do, and how to reproduce it.

## What is out of scope

- The Opengrep engine. This project does not ship it; you build it yourself
  (`docs/BUILD.md`). Report an engine issue to the Opengrep project.
- A weakness in a codebase that the maps label. The maps list places to look
  and assert no defect; report such a weakness to that project.
- A missing or wrong label is a map bug, not a vulnerability: open an issue.
