## What problem do we have?
Two of slice 14's labels, both confirmed in C91, disagree. The label review confirmed slice 19's judgement call 1 from source:
- `javax.naming.directory.DirContext.search` and `InitialDirContext.search` carry sink/net-outbound and source/network, but not the sink/deserialize that `javax.naming.Context.lookup` carries.
- With the returning-object flag set, a search decodes each result through the same `Obj.decodeObject`, gated the same way (`LdapSearchEnumeration.java` lines 111–116, `LdapCtx.java` line 1081).

Slice 20 may edit `maps/java.yaml` only for a carried C75 shortfall or a `seed:` note, so it cannot fix this as planned.

## How will we solve it?
C98 is a routing Gate 4 update. You answered "agree": widen slice 20 instead of adding a slice. Slice 20's Exact files change:

```diff
- `maps/java.yaml` (only for a carried C75 shortfall or a `seed:` note)
+ `maps/java.yaml` (only for a carried C75 shortfall, a `seed:` note, or C98's
+   two `search` labels)
```

- Slice 20 may add sink/deserialize to `javax.naming.directory.DirContext.search` and `javax.naming.directory.InitialDirContext.search`. The collapsed-overload rule covers every overload.
- The note cites the decode path.
- The label review (C81) reviews the two labels.
- A new line in the "Slice 20:" witness commands checks it (prints 0 today):

```bash
grep -E 'api: javax.naming.directory.(Initial)?DirContext.search,' maps/java.yaml | grep -c 'role: sink, facet: deserialize,'   # prints 2 (C98)
```

The same commit records C98's other part: your "continue" confirms slice 19's calls 2–5 as listed. Each restates a cost you confirmed earlier (C88, C84, C89, C84).

**What stays the same:**
- No other map change. No other scope widens.
- No other slice's row, witness or dependency changes. Slice 20 still depends on slice 19.
- Recall stays the same: 0 corpus files in remoting or Stapler use `javax.naming` (C7).

## How will we confirm it is solved?
All of this is planned. Nothing has run.

```text
both search ids carry sink/deserialize
  -> prints 2                      -> the C98 line of the Slice 20 witness
the two labels and their note
  -> no FIX finding                -> label review (C81), slice 20 code-review
whole slice
  -> witness (1)-(5) pass          -> Slice 20 witness commands
```

Recommendation: approve. This resolves the one inconsistency slice 19 found with one label on two ids. It adds no slice. Its check prints 0 today and also fails on the wrong label. Gate QA found no blocking issue.

Limits:
- N1: the check would also match a note that contains the exact literal `role: sink, facet: deserialize,`. The label review reads both entries and would catch that.
- Gate QA's checks against scratch copies of `maps/java.yaml` used native grep/sed (Manual tier). The JDK decode-path facts come from slice-19.md and the label review, not from QA reading the JDK.
- slice-20.md is a planned output, not evidence.

Status: Gate 4 is in progress for C98. sf-gate-qa round 1 was REVISE. R1: `facet: deserialize` also matched the source facet `deserialized`, which 75 map entries carry, so the check could pass on the wrong label. It was fixed to the exact `role: sink, facet: deserialize,`. Round 2 is READY (`gate-4-qa.md`). QA ran the line on scratch copies of the map:
- unchanged map: 0
- source/deserialized added: 0
- a note that mentions the facet: 0
- sink/deserialize on both entries: 2
- sink/deserialize on `DirContext.search` only: 1

`router gate-qa verify` returned READY. READY is not your approval.

Sources: 04-slices.md (C98, slice 20 row, Slice 20 witness commands, Slice 20 interfaces); gate-4-qa.md (R1, N1, Limitations); round 1 report `.gate-4-qa.md.d98s1.tmp` (R1, 75 entries); maps/java.yaml L1326, L1353, L1360.

Approve the Gate 4 update (C98), or what should change?
