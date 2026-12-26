#!/usr/bin/env bash
# make-lock.sh <corpus>: write tools/oracle/java/deps/<corpus>.lock, the corpus's
# dependency jars, without running its build on the host (java-map C18, C43, C49).
#
# Run by hand once per corpus pin, after a one-time
#     podman pull "$IMAGE@sha256:$DIGEST"
# Maven runs only inside a disposable container of that pinned image, on the
# default podman machine (C49). The corpus enters by clone and checkout of its pin
# from corpus.yaml inside the container, never by a bind mount; the only volume is
# a fresh `mktemp -d` scratch directory outside the repository. Inside, the build
# resolves the jars javac needs (compile, provided and system scope) through the
# two allowed hosts only, and writes one lock line per jar:
#     <group> <artifact> <version> <classifier or -> <host> <sha256>   (tab-separated)
# The host is the repository Maven resolved the jar from (_remote.repositories),
# and the jar's SHA-1 matched the host's published .sha1. The corpus's own reactor
# modules, which the oracle compiles from source, are not locked.
#
# Intake (C43): the host reads only $OUT/<corpus>.lock, after lstat shows a regular
# file of at most 1 MiB; `javadeps check-lock` checks it (bad lines by number only)
# before anyone reads it; then it is copied by content. Container logs reach the
# terminal only through `cat -v`. The lock is then reviewed against the POMs (C18).
#
# JAVA_LOCKS overrides the destination directory (tests).
set -euo pipefail

# maven:3.9-eclipse-temurin-21, linux/arm64 manifest (Maven 3.9.16, Temurin 21.0.12.1, git 2.43.0)
IMAGE=docker.io/library/maven
DIGEST=71a6832f657180ea206901ffc548c0e73a257cb09b4912619177586d0268d59c

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
ROOT=$(cd "$HERE/../../../.." && pwd -P)
PY=$ROOT/.venv/bin/python
LOCKS=${JAVA_LOCKS:-$HERE}
MAX_LOCK=1048576

[ $# -eq 1 ] || { echo "usage: make-lock.sh <corpus>" >&2; exit 2; }
c=$1

# repo and pin from corpus.yaml, validated by corpus.load
spec=$("$PY" - "$ROOT/tools" "$c" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import corpus
by = {c.name: c for c in corpus.load()}
c = by.get(sys.argv[2])
if c is None or "java" not in c.langs:
    sys.exit(f"error: corpus {sys.argv[2]!r}: no java corpus of that name in corpus.yaml")
print(c.name, c.repo, c.commit)
PY
) || exit 1
read -r c repo commit <<< "$spec"

# The script the container runs: bash -c "$INNER" make-lock <corpus> <repo> <commit>.
# Read with `read -d ''`, not $(cat <<…): macOS's bash 3.2 cannot parse case
# patterns inside a command substitution. read exits 1 at end of input.
IFS= read -r -d '' INNER <<'INNER' || true
set -euo pipefail
c=$1 repo=$2 commit=$3
W=/root/make-lock
mkdir -p "$W"
cd "$W"
git -c core.hooksPath=/dev/null clone --quiet --no-checkout -- "$repo" src
git -C src -c core.hooksPath=/dev/null -c advice.detachedHead=false checkout --quiet "$commit" --
[ "$(git -C src rev-parse HEAD)" = "$commit" ] || { echo "error: $c: HEAD is not the pin" >&2; exit 1; }
# every repository Maven may use is one of the two allowed hosts (C19)
cat > settings.xml <<'XML'
<settings>
  <mirrors>
    <mirror><id>central</id><mirrorOf>central</mirrorOf><url>https://repo1.maven.org/maven2/</url></mirror>
    <mirror><id>repo.jenkins-ci.org</id><mirrorOf>*,!central</mirrorOf><url>https://repo.jenkins-ci.org/public/</url></mirror>
  </mirrors>
</settings>
XML
cd src
# `package` (tests skipped) so a reactor sibling resolves to its built jar (MDEP-187);
# -C fails on a checksum mismatch; includeScope=compile is compile+provided+system
mvn -B -C -ntp -s "$W/settings.xml" -Dmaven.repo.local="$W/m2" \
  -DskipTests -Denforcer.skip=true -Dspotless.check.skip=true -Dspotless.apply.skip=true \
  -Dspotbugs.skip=true -Dcheckstyle.skip=true -Dmaven.javadoc.skip=true -Djacoco.skip=true \
  -Dlicense.skip=true -Dmaven.source.skip=true -Dinvoker.skip=true \
  package dependency:copy-dependencies -DincludeScope=compile \
  -Dmdep.useRepositoryLayout=true -DoutputDirectory="$W/deps"
cd "$W/deps"
built=$(find "$W/src" -path '*/target/*.jar' -type f -exec sha256sum {} + | cut -d' ' -f1 | sort -u)
: > "$W/lock"
while IFS= read -r -d '' f; do
  rel=${f#./}
  file=${rel##*/}; d=${rel%/*}
  version=${d##*/}; d=${d%/*}
  artifact=${d##*/}; group=${d%/*}; group=${group//\//.}
  coord="$group:$artifact:$version"
  base="$artifact-$version"
  case $file in
    "$base.jar") classifier=- ;;
    "$base-"*.jar) classifier=${file#"$base-"}; classifier=${classifier%.jar} ;;
    *) echo "error: $c: unexpected jar name $rel" >&2; exit 1 ;;
  esac
  sum=$(sha256sum < "$f" | cut -d' ' -f1)
  m2=$W/m2/$rel
  if [ ! -f "$m2" ]; then
    if grep -qx "$sum" <<< "$built"; then echo "reactor module, compiled from source, not locked: $coord"; continue; fi
    echo "error: $c: $coord ($file) was not resolved from a repository" >&2; exit 1
  fi
  cmp -s "$f" "$m2" || { echo "error: $c: $coord: the copy differs from the local repository" >&2; exit 1; }
  ids=$(awk -F'>' -v f="$file" '$1 == f { sub(/=$/, "", $2); print $2 }' "${m2%/*}/_remote.repositories")
  case $ids in
    central) host=https://repo1.maven.org/maven2/ ;;
    repo.jenkins-ci.org) host=https://repo.jenkins-ci.org/public/ ;;
    *) echo "error: $c: $coord: resolved from repository id(s) '$ids', not one allowed host" >&2; exit 1 ;;
  esac
  [ -f "$m2.sha1" ] || { echo "error: $c: $coord: no .sha1 from the host" >&2; exit 1; }
  published=$(head -c 40 "$m2.sha1" | tr 'A-F' 'a-f')
  [ "$published" = "$(sha1sum < "$f" | cut -d' ' -f1)" ] || { echo "error: $c: $coord: SHA-1 differs from the host's .sha1" >&2; exit 1; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$group" "$artifact" "$version" "$classifier" "$host" "$sum" >> "$W/lock"
  echo "locked: $coord $classifier from $ids"
done < <(find . -name '*.jar' -type f -print0)
LC_ALL=C sort "$W/lock" > "/out/$c.lock"
echo "lock lines: $(wc -l < "/out/$c.lock")"
INNER

TMPBASE=${TMPDIR:-/tmp}
TMPBASE=${TMPBASE%/}
OUT=$(mktemp -d "$TMPBASE/make-lock.XXXXXXXX")
LOG=$(mktemp "$TMPBASE/make-lock-log.XXXXXXXX")
trap 'rm -rf "$OUT"' EXIT
case "$(cd "$OUT" && pwd -P)/" in
  "$ROOT"/*) echo "error: the scratch directory $OUT is inside the repository" >&2; exit 1 ;;
esac

echo "make-lock: $c at $commit in $IMAGE@sha256:$DIGEST" >&2
if ! podman run --rm --pull=never --cap-drop=all --security-opt=no-new-privileges -v "$OUT":/out:rw \
       "$IMAGE@sha256:$DIGEST" bash -c "$INNER" make-lock "$c" "$repo" "$commit" > "$LOG" 2>&1; then
  echo "error: $c: the container failed; the end of its log, through cat -v:" >&2
  tail -n 60 "$LOG" | cat -v >&2
  echo "the whole log is kept in $LOG; read it with cat -v" >&2
  exit 1
fi
echo "the end of the container log, through cat -v:" >&2
tail -n 40 "$LOG" | cat -v >&2
rm -f "$LOG"

f=$OUT/$c.lock
if [ -L "$f" ] || [ ! -f "$f" ]; then
  echo "error: $c: the container's $c.lock is not a regular file" >&2
  exit 1
fi
size=$(wc -c < "$f" | tr -d ' ')
if [ "$size" -gt "$MAX_LOCK" ]; then
  echo "error: $c: the container's $c.lock is over 1 MiB ($size bytes)" >&2
  exit 1
fi
"$PY" "$ROOT/tools/javadeps.py" check-lock "$f" || { echo "error: $c: check-lock refused the lock" >&2; exit 1; }
mkdir -p "$LOCKS"
cat < "$f" > "$LOCKS/.$c.lock.tmp"
mv -f "$LOCKS/.$c.lock.tmp" "$LOCKS/$c.lock"
echo "wrote $LOCKS/$c.lock ($(wc -l < "$LOCKS/$c.lock" | tr -d ' ') lines); review it against the corpus POMs (C18)" >&2
