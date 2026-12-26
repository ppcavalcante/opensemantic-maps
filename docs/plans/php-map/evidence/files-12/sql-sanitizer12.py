#!/usr/bin/env python3
"""php-map slice 12, fix round 1 (judgement call 1 and the bind alternative): the functions
holding a sink/sql point, how many of them tools/compose.py's sink-sanitizer query lists (any
sanitizer facet clears a function, q_sink_sanitizer), how many of those hold a PDO.PDO.prepare
point, and how many would leave the list if the bound values were sanitizer/escape-sql points.

Usage (from the repository root):
  python3 sql-sanitizer12.py <name> <poi.jsonl> <oracle.tsv> <binds.jsonl> [...]
<binds.jsonl> is tools/feed.py's output for a scan with binds12.yaml: name-only matches of the
calls that pass bound values. A match counts only where the oracle has a site of a bind id on
its line, so the receiver's type is the oracle's, not the name's; the name-only count, an upper
bound, is printed beside it, with the functions it adds. Refuses empty input."""
import json, sys, types
sys.path.insert(0, "tools")
import compose

BIND_IDS = {"PDO.PDOStatement.bindValue", "PDO.PDOStatement.bindParam", "PDO.PDOStatement.execute",
            "mysqli.mysqli_stmt.bind_param", "mysqli.mysqli_stmt_bind_param", "mysqli.mysqli_stmt.execute",
            "mysqli.mysqli_stmt_execute", "pgsql.pg_query_params", "pgsql.pg_execute",
            "pgsql.pg_send_query_params", "pgsql.pg_send_execute", "sqlite3.SQLite3Stmt.bindValue",
            "sqlite3.SQLite3Stmt.bindParam", "oci8.oci_bind_by_name", "oci8.oci_bind_array_by_name",
            "odbc.odbc_execute"}
args = sys.argv[1:]
if not args or len(args) % 4:
    sys.exit("error: give <name> <poi.jsonl> <oracle.tsv> <binds.jsonl> quadruples")
q = types.SimpleNamespace(facet="sql", all_sources=False)
for name, poi, oracle, binds in zip(args[::4], args[1::4], args[2::4], args[3::4]):
    sites = {}
    for line in open(oracle):
        if line.startswith("#"):
            continue
        c = line.rstrip("\n").split("\t")
        if c[0] in BIND_IDS:
            sites.setdefault((c[2], int(c[3])), set()).add(c[0])
    bind_recs = [json.loads(l) for l in open(binds)]
    typed = [r for r in bind_recs if (r["where"]["file"], r["where"]["line"]) in sites]
    ids = sorted({i for s in sites.values() for i in s})
    print(f"{name}: oracle bind sites {len(sites)} ({', '.join(ids) or 'none'}); name-only matches {len(bind_recs)}, on an oracle bind site {len(typed)}")
    keyof = lambda r: (r["where"]["file"], r["where"]["function"], r["where"].get("function_line"), r["where"].get("function_column"))  # noqa: E731
    bind_fns = {keyof(r) for r in typed if r["where"].get("function")}
    name_fns = {keyof(r) for r in bind_recs if r["where"].get("function")}
    for map_only in (False, True):
        pts = compose.load(poi, False, map_only)
        if not pts:
            sys.exit(f"error: {poi}: no points")
        g = compose.by_function(pts)
        sql = {k for k, rs in g.items() if any(compose.role(r) == "sink" and r["labels"]["facet"] == "sql" for r in rs)}
        listed = {k for k, _ in compose.q_sink_sanitizer(g, q)}
        prep = {k for k in listed if any(r["labels"]["api"] == "PDO.PDO.prepare" for r in g[k])}
        leave = listed & bind_fns
        leave_name = listed & name_fns
        tag = "map" if map_only else "+overlay"
        print(f"  {tag}: sink/sql functions {len(sql)}; on sink-sanitizer --facet sql {len(listed)}; of those holding PDO.PDO.prepare {len(prep)}; holding a bound value {len(leave)} by the oracle's type, {len(leave_name)} by name only (would leave the list as sanitizer/escape-sql)")
        for k in sorted(leave_name - leave):
            lines = sorted(r["where"]["line"] for r in bind_recs if keyof(r) == k)
            print(f"    by name only: {k[0]}:{k[2]} {k[1]} (bind lines {', '.join(map(str, lines))})")
    unanchored = [r for r in typed if not r["where"].get("function")]
    if unanchored:
        print(f"  bind sites with no function: {len(unanchored)}")
