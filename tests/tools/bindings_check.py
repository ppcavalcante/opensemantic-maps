"""
The one check of a `--bindings` sidecar that every oracle's smoke test uses
(release 03 C38). It reads the sidecar against `tools/oracle/bindings.json`
and `tools/oracle/BINDINGS.md`:

- `schemaVersion` is `bindings.json`'s; `language` is the oracle's own and is
  one of `bindings.json`'s `languages`;
- the sidecar holds the fields `BINDINGS.md:5` names (`schemaVersion`,
  `language`, `frames`), and each frame holds backend, dispatch, receiver,
  call, arguments, target (or null) and gaps;
- every span (any object with `start` and `end`) names a file under the source
  root and is a `[start,end)` pair with 0 <= start <= end <= that file's byte
  length as stored; a sidecar with no span at all is a problem, since every smoke
  fixture holds a call.

`tree` lists what a directory holds, so each smoke test can assert the exact
set of files a run creates (C54).
"""
import json, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
CAPABILITY = ROOT / "tools" / "oracle" / "bindings.json"
SIDECAR_FIELDS = ("schemaVersion", "language", "frames")                   # BINDINGS.md:5
FRAME_FIELDS = ("backend", "dispatch", "receiver", "call", "arguments", "target", "gaps")  # BINDINGS.md:5


def sidecar_problems(path, language, root):
    """the sidecar at `path`, written by the `language` oracle over the source root
    `root` -> a list of problems, empty when it passes C38"""
    capability = json.loads(CAPABILITY.read_text(encoding="utf-8"))
    try:
        doc = json.loads(pathlib.Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return [f"sidecar unreadable as one JSON document: {e}"]
    if not isinstance(doc, dict):
        return ["sidecar is not a JSON object"]
    problems = [f"sidecar lacks {f}" for f in SIDECAR_FIELDS if f not in doc]
    if "schemaVersion" in doc and doc["schemaVersion"] != capability["schemaVersion"]:
        problems.append(f"schemaVersion {doc['schemaVersion']!r} is not bindings.json's {capability['schemaVersion']!r}")
    if "language" in doc and (doc["language"] != language or doc["language"] not in capability["languages"]):
        problems.append(f"language {doc['language']!r} is not {language!r} or not in bindings.json's languages")
    frames = doc.get("frames", [])
    if not isinstance(frames, list):
        return problems + ["frames is not a list"]
    for n, frame in enumerate(frames):
        if not isinstance(frame, dict):
            problems.append(f"frame {n} is not an object")
            continue
        problems += [f"frame {n} lacks {f}" for f in FRAME_FIELDS if f not in frame]
    root = os.path.realpath(root)
    sizes, spans = {}, 0
    for span in _spans(doc):
        spans += 1
        file, start, end = span.get("file"), span.get("start"), span.get("end")
        if not isinstance(file, str) or not all(type(x) is int for x in (start, end)):
            problems.append(f"span {span!r} is not a file and two integers")
            continue
        full = os.path.realpath(os.path.join(root, file))
        if os.path.isabs(file) or not full.startswith(root + os.sep) or not os.path.isfile(full):
            problems.append(f"span file {file!r} is not a file under the source root")
            continue
        size = sizes.setdefault(full, os.path.getsize(full))
        if not 0 <= start <= end <= size:
            problems.append(f"span {file}:[{start},{end}) is not within 0..{size}")
    if spans == 0:
        problems.append("sidecar holds no span")
    return problems


def _spans(value):
    if isinstance(value, dict):
        if "start" in value and "end" in value:
            yield value
        for v in value.values():
            yield from _spans(v)
    elif isinstance(value, list):
        for v in value:
            yield from _spans(v)


def tree(directory):
    """every path under `directory`, relative and sorted, links included and not followed"""
    d = pathlib.Path(directory)
    return sorted(str(p.relative_to(d)) for p in d.rglob("*"))
