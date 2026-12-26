#!/usr/bin/env python3
"""
Split every Express surface id into the classification slice that decides it
(express-map C70, C78 (7)); stdout is evidence/class-groups.tsv, one line per id,
`<slice>\t<id>`, sorted by slice, then by id in code-point order.

    .venv/bin/python docs/plans/express-map/evidence/class-groups.py > docs/plans/express-map/evidence/class-groups.tsv

    7   express.Request and its members (sources)
    8   express.Response and its members (sinks and outputs)
    9   express.Application, express.Express, express.Router, express.IRouter*,
        express.IRoute* and their members; the handler types; and two ids C78 (7)
        does not name (slice-6.md, Deviations):
          express.Route, the Route class whose instances `IRoute` types (C88: a
          supplement row, exported by both majors' lib/express.js), so the
          `route` of C70's group;
          express.NextFunction, the third parameter of every handler (C25's arity
          rows), so it is decided with the handlers it is passed to
    10  every other id

The handler types are the module-level type ids named `<Capital>…Handler` (express.Handler,
RequestHandler, ErrorRequestHandler, RequestParamHandler): the types C13 and C25
read the handler parameters from. The surface's ids come from its first column;
a line that is empty or starts with `#` is a header. An id twice in the surface,
or none at all, exits 1.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
SURFACE = ROOT / "coverage/javascript-ext-express-api-surface.txt"

GROUP_9 = re.compile(r"express\.(Application|Express|Router|IRouter\w*|IRoute\w*|Route|NextFunction|(?:[A-Z]\w*)?Handler)(\..+)?")


def slice_of(sid):
    if sid == "express.Request" or sid.startswith("express.Request."):
        return 7
    if sid == "express.Response" or sid.startswith("express.Response."):
        return 8
    if GROUP_9.fullmatch(sid):
        return 9
    return 10


def main():
    ids = [line.split("\t", 1)[0] for line in SURFACE.read_text(encoding="utf-8").splitlines()
           if line and not line.startswith("#")]
    if not ids:
        sys.exit(f"error: {SURFACE}: no ids")
    if len(set(ids)) != len(ids):
        sys.exit(f"error: {SURFACE}: an id twice")
    for n, sid in sorted((slice_of(i), i) for i in ids):
        print(f"{n}\t{sid}")


if __name__ == "__main__":
    main()
