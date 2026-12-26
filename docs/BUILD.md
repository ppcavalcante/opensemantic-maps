# Obtaining the Opengrep engine

The engine is a **pinned dependency**, not part of this repo. `engine.yaml`
records the version, `1.30.0`, and the commit,
`43622ac0bd991ed85b0de359f0b626241194c26f`. Never edit the engine checkout
from here.

No published Opengrep release is that commit. The v1.30.0 release binary and
Opengrep's `install.sh` are **not** the pin: they report the same version,
`1.30.0`, so `--version` cannot tell them apart. You build the engine from
source at the full SHA, as below.

Verified on macOS arm64, 2026-12-24, producing `1.30.0` from
`43622ac0bd991ed85b0de359f0b626241194c26f`.

---

## Prerequisites

| Requirement | Verified working | Constraint |
|---|---|---|
| macOS arm64 with Homebrew in `/opt/homebrew` | | the only platform these steps were run on |
| Xcode command-line tools | Apple clang 21.0.0 | `cc`, `make`, `strip` |
| opam | 2.6.1 | installed by the `brew install` step below |
| OCaml | 5.4.1 | `opam/semgrep.opam:24` requires `>= 5.2.1` |
| dune | 3.25.0 | installed into the switch by `make setup` |
| **bash** | **5.3.20** | **≥ 5 required — see gotcha 1** |
| brew deps | `pkg-config pcre2 gmp libev coreutils gettext` | `BREW_DEPS` in `Makefile:302` |
| network | | github.com (the clone, its submodules, the tree-sitter runtime), opam.ocaml.org (the opam packages) |
| disk | about 4 GB | the checkout with `_build` 2.9 GB, the opam root 1.0 GB — see gotcha 3 |

opam's package repository is read live from opam.ocaml.org, so the switch gets
the package versions current on the day you build, not those of the build the
published numbers were measured with. On 2026-12-24 a build by these steps
(dune 3.25.0) gave the same results as that build: `tools/scan.sh` over
caddy's 350 tracked `.go` files with `rules/go`, 3,342 results from each
engine, equal after sorting by path, line and rule id.

---

## Procedure

Run the `sh` blocks below in order, in one shell session, from an empty
directory that will hold the checkout. Blocks marked `text` are examples and
output, not steps.

### 1. Choose where opam keeps its state

The steps make a fresh opam root, so the build reads nothing from an opam setup
you may already have. Pick an empty directory for it and export `OPAMROOT`
before you start, for example:

```text
export OPAMROOT="$HOME/opengrep-opam"
```

Keep the same `OPAMROOT` in every shell you build or rebuild the engine from.

### 2. Install the Homebrew packages

```sh
brew install pkg-config pcre2 gmp libev coreutils gettext bash opam
```

Make sure `/opt/homebrew/bin` comes before `/bin` on `PATH`, so that `bash` is
Homebrew's (gotcha 1). A package that is already installed is left as it is.
With `HOMEBREW_NO_INSTALL_UPGRADE=1` set, an installed but outdated one is
reported as `Error: <package> … is already installed`, and the step still goes
on and succeeds.

### 3. Create the opam root and the OCaml switch

```sh
: "${OPAMROOT:?set OPAMROOT first, see step 1}"
opam init --bare --no-setup -y
opam switch list --short | grep -qx opengrep || opam switch create opengrep ocaml-base-compiler.5.4.1 -y
eval "$(opam env --switch=opengrep --set-switch)"
```

`--no-setup` leaves your shell's startup files alone, so a new shell needs the
`eval` line again. The switch is created once; on a rerun the third line does
nothing.

### 4. Clone, check out the pin, and confirm it

```sh
git clone https://github.com/opengrep/opengrep.git
cd opengrep
git -c advice.detachedHead=false checkout 43622ac0bd991ed85b0de359f0b626241194c26f
git rev-parse HEAD
( [ "$(git rev-parse HEAD)" = 43622ac0bd991ed85b0de359f0b626241194c26f ] || { echo "error: HEAD is not the pin; stop here" >&2; exit 1; } )
```

`git rev-parse HEAD` must print `43622ac0bd991ed85b0de359f0b626241194c26f`,
and the line after it prints nothing. If it prints an error, stop: the
checkout is not the pinned commit, and the submodule step would fetch whatever
that other commit names.

### 5. Fetch the submodules

```sh
git submodule update --init --recursive
```

There are 39 submodules. If this step is interrupted, read gotcha 2 before
going on.

### 6. Build

```sh
make setup
make
./bin/opengrep --version
```

`make setup` checks bash, builds the tree-sitter runtime inside the checkout
and compiles about 165 opam packages into the switch. On an Apple-silicon Mac
on 2026-12-24, steps 2–6 took about 8 minutes from an empty opam root. `make` builds
`bin/opengrep`, a symlink to `_build/default/src/main/Main.exe`. There is
nothing to install; run it in place. The last line prints:

```text
1.30.0
```

### 7. Point this project at it

From this repository's root, set `OPENGREP_BIN` to the binary you built
(`tools/_common.sh` tries it first; a sibling `../opengrep` checkout also
works) and run the seed rule's test, for example:

```text
export OPENGREP_BIN=<the checkout>/bin/opengrep
"$OPENGREP_BIN" scan --test --config seed/cmdi-from-request.yaml seed/cmdi-from-request.go
```

It prints `1/1: ✓ All tests passed`.

---

## Gotchas

These cost real time. They are the reason this file exists.

### 1. macOS system bash fails the build gate

`make setup` runs `scripts/check-bash-version` (`Makefile:428`), which requires
bash ≥ 5. macOS ships 3.2 (2007). Fix: `brew install bash` (step 2), and
confirm `/opt/homebrew/bin` precedes `/bin` on `$PATH`.

Note what this gate is and is not. The script's header comment
(`scripts/check-bash-version:5-6` at the pin) says the bash requirement is for
the maintenance scripts that build and test the engine, **not for running it**.
So it guards the dev scripts only. The built binary has no bash dependency, and
`/bin/bash` is untouched.

### 2. An interrupted submodule clone reports itself clean

If the clone dies partway — a full disk is the likely cause, since the
submodules are large — a submodule can end up **registered but empty** while
`git submodule status` reports it at the expected commit. The build then fails
with a misleading error:

```text
File "languages/crystal/generic/dune", line 8, characters 3-27:
Error: Library "tree-sitter-lang.crystal" not found.
```

The directory contains only a `.git` file. Detect every instance, from the
checkout:

```text
for d in languages/*/tree-sitter/*/; do [ -f "$d/lib/dune" ] || echo "$d"; done
```

Fix each one it lists:

```text
git submodule update --init --force --recursive <path>
```

Worth running that detection check proactively after any interrupted clone —
the failure surfaces much later, as a confusing dune error.

### 3. Disk space

The submodules, the opam switch and `_build` together need about 4 GB (measured
2026-12-24: the checkout 2.9 GB, of which `_build` is 2.0 GB, and the opam root
1.0 GB). A build
that runs out of space mid-clone produces gotcha 2 rather than a clear error.
Check free space before starting.

---

## Verifying a build

From the checkout:

```text
./bin/opengrep --version                  # 1.30.0
./bin/opengrep --core --help | head -3    # low-level engine reachable
./bin/opengrep show supported-languages   # 64
```

A useful smoke test across languages — write a rule matching a construct in
Python, Go, Java, Ruby, TypeScript, Rust and Crystal, and confirm zero parse
errors. Crystal is worth including specifically: it is the submodule that
failed in gotcha 2, so it is the canary for a partial checkout.

---

## Moving the pin

Before changing `engine.yaml`:

1. Rebuild at the new commit, by its full SHA.
2. Run corpus regression (`corpus.yaml`) and diff per-rule hit counts.
3. Only then move the pin.

This exists because upstream behaviour has been observed to change silently —
see §5.1 of `ENGINE-NOTES.md`, where an unrelated file in an unscanned directory
flipped a finding from 1 to 0.
