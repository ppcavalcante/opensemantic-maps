"""The distinct oracle ids pip and borg use, one per line, sorted (LC_ALL=C), ids only (T37).

Run with .venv-oracle/bin/python. For each corpus it takes the file list from
`tools/corpus.py files`, runs the fixed oracle once per platform (linux, win32,
darwin) under `tools/limit.py`, and prints the union of column 1 of every
non-comment row. No counts, forms, corpus names or header: the classifier of
slice 7 works blind to them (04-slices.md, Slice 7). Exits non-zero if any run
fails or the union is empty.
"""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
VENV_PY = os.path.join(REPO, ".venv", "bin", "python")
ORACLE_PY = sys.executable
LIMIT = os.path.join(REPO, "tools", "limit.py")
ORACLE = os.path.join(REPO, "tools", "oracle", "python", "oracle.py")
CORPUS_PY = os.path.join(REPO, "tools", "corpus.py")
CORPORA = ("pip", "borg")
PLATFORMS = ("linux", "win32", "darwin")
SECONDS = "1800"


def die(msg):
    sys.stderr.write(f"entry-ids: {msg}\n")
    sys.exit(1)


def ids_of(tsv_text):
    return {line.split("\t", 1)[0] for line in tsv_text.splitlines() if line and not line.startswith("#")}


def main():
    tmp = tempfile.mkdtemp(prefix="entry-ids-")
    try:
        ids = set()
        for c in CORPORA:
            listf = os.path.join(tmp, f"{c}.files")
            with open(listf, "w", encoding="utf-8") as fh:
                p = subprocess.run([VENV_PY, CORPUS_PY, "files", c, "--refused", os.devnull],
                                   cwd=REPO, stdout=fh, stderr=subprocess.PIPE, text=True)
            if p.returncode != 0:
                die(f"corpus.py files {c} failed ({p.returncode}): {p.stderr.strip()}")
            if os.path.getsize(listf) == 0:
                die(f"corpus.py files {c} listed no files")
            for plat in PLATFORMS:
                p = subprocess.run([VENV_PY, LIMIT, "--seconds", SECONDS, "--",
                                    ORACLE_PY, ORACLE, "--root", os.path.join(REPO, "corpus", c),
                                    "--files", listf, "--platform", plat],
                                   cwd=REPO, capture_output=True, text=True)
                if p.returncode != 0:
                    die(f"oracle failed ({p.returncode}) on {c} {plat}: {p.stderr.strip()[-2000:]}")
                ids |= ids_of(p.stdout)
        if not ids:
            die("the union of oracle ids is empty")
        # LC_ALL=C order is byte order; ids are ASCII identifiers, so code-point order is the same.
        sys.stdout.write("".join(i + "\n" for i in sorted(ids, key=lambda s: s.encode("utf-8"))))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
