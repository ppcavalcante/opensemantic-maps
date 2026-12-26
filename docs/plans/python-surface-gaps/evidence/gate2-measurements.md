# Measurements made by Gate 2 QA (copied here because each round replaces `gate-2-qa.md`)

The `sf-gate-qa` reviewer made these in rounds 2 and 3 on 2026-09-27. All are Manual tier, from in-memory Python passes; nothing was written to the repository.

## Round 2 Q1: new override ids drop receivers from existing rules

- Among 380 new member names, one is an override of a member that is already mapped on a base class: `importlib.resources.simple.ResourceContainer.joinpath`. Later versions removed this override; 3.14 still inherits it.
- The rule generator skips a subclass that has its own entry for the member, so this new id removes `ResourceContainer` from the receivers of the mapped `importlib.resources.abc.Traversable.joinpath` (`maps/python.yaml` L1003; its receiver branch is in `rules/python/poi-propagator.yaml` about L33109).
- Method: probe-1's `/tmp/sg-probe` builds, the committed surface's `bases=` fields, and a depth-first approximation of the MRO. This is a lower bound, because win32/darwin 3.11–3.14 were not built.

## Round 3 R1: what "kept" means for a rule

- **(a) A new constructor widens an existing branch rather than adding one.** `_ctor_branches` adds the new `$X = C(...)` and `with C(...) as $X` forms to the `pattern-either` of a rule's first branch. Adding only `ssl._create_unverified_context` (returns `ssl.SSLContext`) makes the `ssl.SSLContext.load_cert_chain` rule lose 1 committed branch word for word (`rules/python/poi-crypto.yaml` L2739–2753) and gain 2. New method-constructor names and new import-guard modules widen branches the same way.
- **(b) Dropping `ResourceContainer` loses 8 committed branches of the `Traversable.joinpath` rule word for word** (about L33008–33112):
  - the typed branch;
  - 2 chained constructor branches;
  - 2 `ResourceHandle.parent` typed-holder branches;
  - 2 `$R.files` branches guarded by `import importlib.resources.simple`;
  - the first branch, which loses 4 constructor alternatives.
- Method: an in-memory rebuild of the rule branches from the committed `build/lang/python.py` and surface, with made-up items added.

## The corpora and `ResourceContainer` (main agent)

`grep -rn 'ResourceContainer' corpus/pip/src corpus/borg/src` finds only pip's vendored `pip/_vendor/distlib/resources.py`, which declares its own `ResourceContainer` class and not the stdlib one. `scan-results/{pip,borg}.oracle.tsv` have 0 `ResourceContainer` sites. So C11's narrowing cannot change recall on pip or borg.

## Round 4 R1: fixtures sample the receivers, not all of them

- `synth` (`build/lang/python.py` L392-407, L472-540) writes a few fixture lines per member entry, each receiver built one way: the first constructor in sorted order, an annotation naming the owner class only, the first typed holder, and a call on the class itself.
- On the committed map and surface, 463 of 1,336 member entries have subclass receivers. 2,294 of those subclass receivers have no typed fixture line. 846 entries have more than one constructor, and 166 have more than one typed holder.
- A new override that dropped one of those receivers would leave every committed fixture line matched. Hence C10's detector: it compares the full `Index` receiver, constructor and typed-holder sets.
- Achievability of the fixture part:
  - all 2,439 Python rule ids have at least one `ruleid:` line in the committed generated and hand fixtures;
  - the pinned engine's `scan --test --json` reports `expected_lines` and `reported_lines` for each rule and fixture;
  - `make generate` overwrites `tests/python/generated/`, so the check runs the committed copies.
- The one committed line C11 allows to be missed is `tests/python/generated/poi-propagator/01.py` L1440 (`ResourceHandle.parent`).

## Round 5 R2: a dropped receiver takes its constructors and typed holders with it

The reviewer added only `importlib.resources.simple.ResourceContainer.joinpath` to the committed surface and compared the committed `Index` sets for `importlib.resources.abc.Traversable.joinpath`:
- **Receivers:** loses `ResourceContainer`.
- **Constructors:** lose `ResourceContainer` and `importlib.resources.simple.TraversableReader.files` (a method).
- **Typed holders:** lose `importlib.resources.simple.ResourceHandle.parent` (a property).

`Index.receivers` (`build/lang/python.py` L175-183) is the only place an overriding subclass is skipped, and the constructor and typed-holder sets are built from it. So comparing the full sets catches every dropped receiver.
