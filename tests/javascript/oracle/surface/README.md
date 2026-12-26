Canned `jsmap.js surface --node N` runs (22.txt, 24.txt, 26.txt) and a canned `runtime` run (runtime.txt) for tests/tools/test_surface_javascript.py (js-map T19, T20, T66, T71). The tests replace `surface_javascript.run_node` with these files.

They are shaped like the real runs (evidence/slice-2.md) and like probe-5's kind changes:
- `path.join` a method of the module object in 22/24 and a function in 26; `path.sep` property then variable; `path.posix` a property row in 22/24 that is only an alias path (`path.posix.join`) in 26 (C75);
- `url.URL` a class in 22/24 and a constructible variable in 26; `fs.statSync` a callable variable then a function; `diagnostics_channel.TracingChannel` a class then an interface; `fs.Shape` a class then a function (C77);
- `stream.Readable.event:data` declared in 22/24 and `http.IncomingMessage.event:data` (IncomingMessage extends stream.Readable) only in 26 (C66);
- `legacy.old` only in 22, `fs.newer` from 24 on, `fs.exists` deprecated and absent from 26 (C11); `http.IncomingMessage.event:aborted` only in 26 with no 22 ancestor declaring it (C66);
- `fs.WriteStream` declares `close` and `ready` in 22/24 and no events in 26, where its base `stream.Writable` declares `close`: `close` folds onto `stream.Writable.event:close`, `ready` keeps `removed=node26` (C32);
- the runtime lists `fs.secretThing`, which no typings line declares (C11), and `fs.constants`, a namespace in 26 (`fs.constants.O_RDONLY`) with no row of its own.
