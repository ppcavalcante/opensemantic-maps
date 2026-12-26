# Candidates 1 — Python corpora for recall (Gate 2, C6)

Date: 2026-09-23 · Measured by the main agent on shallow clones (`git clone --depth 1`) in the session scratchpad.

Columns (all excluding paths containing `/test` and `_vendor/`):
- pyfiles, kLOC: `find -name '*.py'` count and total lines / 1000.
- nosec: lines matching `#.*nosec` — the independent recall floor (the `//nolint:gosec` analogue, D15).
- stdlib-sec: lines matching `subprocess\.|os\.system|pickle\.|tarfile\.|zipfile\.|urllib\.request|socket\.|hashlib\.|sqlite3\.|shutil\.|xml\.etree|ssl\.` — a rough density of security-relevant stdlib use (a grep, not the oracle).
- typed: files containing a return annotation `def ...) -> ` — a proxy for how many receivers mypy can resolve (untyped receivers are counted apart, never as misses — C3).

| repo | head | pyfiles | kLOC | nosec | stdlib-sec | typed |
|---|---|---:|---:|---:|---:|---:|
| pypa/pip | 892d13b | 172 | 36 | 1 | 107 | 143 |
| ansible/ansible | 4a26940 | 596 | 141 | 0 | 364 | 210 |
| openstack/swift | 6b83d7f | 183 | 97 | 20 | 203 | 1 |
| openstack/keystone | c6d3b4e | 358 | 68 | 69 | 18 | 10 |
| borgbackup/borg | 0dd454d | 121 | 42 | 37 | 83 | 22 |
| certbot/certbot | 4856493 | 239 | 43 | 0 | 149 | 120 |
| sphinx-doc/sphinx | b04a210 | 253 | 89 | 0 | 54 | 215 |
| openstack/glance | 669a2a8 | 206 | 43 | 4 | 53 | 0 |

Limits: the heads are the default branch on 2026-09-23 and would be pinned by commit in corpus.yaml; the greps are proxies, not measurements of the map; whether each project type-checks cleanly under mypy 2.3.1 / Python 3.14 is not yet run (borg has C extensions, which mypy sees as missing modules — their receivers become `Any`).
