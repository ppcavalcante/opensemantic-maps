# Probe 5: kind changes across the pinned `@types/node` lines (2026-10-08)

Source: gate-3-qa round 4 (QA3-R4-1). The reviewer wrote a rough TypeScript 6.0.3 walk (`kinds.js`, in the session scratchpad under `qa3r4/`) over probe-4's installed `@types/node` 22.20.5, 24.19.1 and 26.6.4. It listed each module-level id with its kinds per line: 17,611 ids in all. The walk does not reach `global { }` augmentations or members below one level, so these counts are a lower bound.

The main agent tallied the ids whose kind changes between lines. In this tally:
- `function`/`method` count as one family, F.
- `variable`/`property` count as another, V.
- namespaces and type-only changes are left out.
- Line order is 22 -> 24 -> 26; an id absent from 22 shows two kinds.

```text
17 class -> class -> V e.g. buffer.Blob
2 class -> class -> interface e.g. diagnostics_channel.TracingChannel
2 V -> V -> F e.g. fs.lstatSync
1 class -> class -> V+interface e.g. cluster.Worker
1 V -> V -> V+interface e.g. console.Console
1 V -> V -> class e.g. crypto.DiffieHellmanGroup
1 interface -> interface -> V e.g. perf_hooks.Performance
1 V -> F e.g. perf_hooks.Performance.eventLoopUtilization
1 V -> F -> F e.g. perf_hooks.performance.eventLoopUtilization
1 class -> V e.g. url.URLPattern
```

There are 28 ids in all. The main shape is a class in 22/24 that becomes an `interface` + constructible `var` in 26: `buffer.Blob`, `url.URL`, `url.URLSearchParams`, `TextEncoder`/`TextDecoder`, `MessageChannel`/`MessagePort`, and the `perf_hooks` and `stream/web` classes. A `const x: XFn` in 22/24 becoming a `function` in 26 (`fs.statSync`, `fs.lstatSync`) is the second.

The reviewer confirmed five of these in the raw `.d.ts` text: `url.URL`, `fs.statSync`, `buffer.Blob`, `TracingChannel` and `crypto.DiffieHellmanGroup`.
