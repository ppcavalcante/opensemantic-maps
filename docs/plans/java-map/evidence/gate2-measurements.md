# Gate 2 measurements (main agent, 2026-09-29)

## M1. Where Stapler's Jenkins-fork jars are served (threat-model-1 TJ3 (b))

`curl -s -o /dev/null -w '%{http_code}' <url>` on each version directory:

| artifact | repo1.maven.org/maven2 | repo.jenkins-ci.org/public |
|---|---|---|
| org/jenkins-ci/commons-jelly/1.1-jenkins-20260418 | 404 | 200 |
| org/kohsuke/stapler/json-lib/2.4-jenkins-15 | 404 | 200 |
| org/jenkins-ci/commons-jexl/1.1-jenkins-20111212 | 404 | 200 |

So Stapler's lock needs `https://repo.jenkins-ci.org/public/` beside Maven Central.

## M2. A sandbox for producing the lock (threat-model-1 TJ2, D3)

`podman machine list`: `podman-machine-default`, libkrun, running (5 CPUs, 2 GiB); `podman info`: arm64, podman 5.6.2. A disposable container with no host mounts but an output directory is available on this machine.

# Gate 3 measurements (main agent, 2026-09-29)

## M3. `scan --test` accepts `--timeout 0`

`$OG scan --test --timeout 0 --config rules/python/<first>.yaml tests/python/generated/<first>/<first fixture>` → exit 0, "111/111: ✓ All tests passed". So `tools/test-rules.sh` can pass `--timeout 0`.

## M4. The pinned JDK path

`readlink -f /opt/homebrew/opt/openjdk` → `/opt/homebrew/Cellar/openjdk/27`; `java -XshowSettings:properties -version` → `java.vendor = Homebrew`, `java.runtime.version = 27`. `JAVA_HOME` for the Makefile: `/opt/homebrew/Cellar/openjdk/27/libexec/openjdk.jdk/Contents/Home`.

## M5. podman machine mounts (threat-model-2 TJ11)

`~/.config/containers/podman/machine/libkrun/podman-machine-default.json`, `Mounts`: `/Users` -> `/Users`, `/private` -> `/private`, `/var/folders` -> `/var/folders`, all virtiofs, `ReadOnly: false`. So the default machine's VM sees the whole home directory read-write; a container escape into the VM reaches `~/.ssh`, `~/.m2` and tokens.

## M6. Do the jar hosts redirect? (threat-model-2 Limitations)

`curl -sI` on a Stapler fork jar at `https://repo.jenkins-ci.org/public/…/commons-jelly-1.1-jenkins-20260418.jar` -> `HTTP/1.1 200`, no `Location`; on `https://repo1.maven.org/maven2/commons-io/commons-io/2.16.1/commons-io-2.16.1.jar` -> `HTTP/2 200`, no `Location`. Refusing every redirect does not break either host.
