#!/usr/bin/env python3
"""php-map slice 14, fix round 1 (judgement call 20): what the path loaders' source/file-read
points change in `source-sink`, the default query (EXTERNAL sources only, tools/compose.py L48)
and `--all-sources`, each with and without those points, +overlay and map alone, per corpus.

Usage (from the repository root, after make regress-php):
  python3 loaders14.py <name> <poi.jsonl> [...]
Refuses a records file with no points."""
import sys, types
sys.path.insert(0, "tools")
import compose

LOADERS = {
    "dom.DOMDocument.load", "dom.DOMDocument.loadHTMLFile", "SimpleXML.simplexml_load_file",
    "SimpleXML.SimpleXMLElement", "SimpleXML.SimpleXMLIterator", "dom.Dom\\XMLDocument.createFromFile",
    "dom.Dom\\HTMLDocument.createFromFile", "xmlreader.XMLReader.open", "xmlreader.XMLReader.fromUri",
    "tidy.tidy", "tidy.tidy.parseFile", "tidy.tidy_parse_file", "json.JsonIncrementalParser.parseFile",
}


def main():
    pairs = sys.argv[1:]
    if not pairs or len(pairs) % 2:
        sys.exit(__doc__)
    for name, path in zip(pairs[::2], pairs[1::2]):
        for map_only in (False, True):
            pts = compose.load(path, False, map_only)
            if not pts:
                sys.exit(f"error: {path}: no points")
            new = [r for r in pts if compose.role(r) == "source" and r["labels"].get("api") in LOADERS]
            rest = [r for r in pts if not (compose.role(r) == "source" and r["labels"].get("api") in LOADERS)]
            row = []
            for all_sources in (False, True):
                q = types.SimpleNamespace(facet=None, all_sources=all_sources)
                w = len(compose.q_source_sink(compose.by_function(pts), q))
                wo = len(compose.q_source_sink(compose.by_function(rest), q))
                row.append(f"{'--all-sources' if all_sources else 'default'} {wo} -> {w}")
            print(f"{name} {'map' if map_only else '+overlay'}: {len(new)} loader source points; source-sink without -> with them: {'; '.join(row)}")


if __name__ == "__main__":
    main()
